"""Compile reviewed source/edit information to actual Remake prompt/node inputs, offline."""
import argparse
import copy
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

from validate_prompt import SECTIONS, validate


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def relative_input(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Assign a ComfyUI input filename to every connected asset.')
    if PureWindowsPath(value).is_absolute() or PurePosixPath(value).is_absolute() or ':' in value or '..' in value.replace('\\', '/').split('/'):
        raise ValueError('ComfyUI loader filenames must be relative to the input directory.')
    return value


def prepare(analysis, document, request):
    sections = document.get('sections', {})
    if set(sections) != set(SECTIONS) or not all(isinstance(v, str) and v.strip() for v in sections.values()):
        raise ValueError('sections must contain exactly the six nonempty official string fields.')
    source = analysis.get('source', {})
    if source.get('visual_status') != 'reviewed':
        raise ValueError('Resolve critical visual evidence before compiling a ready delivery; extraction is not review.')
    requirements = analysis.get('requirements', {})
    if not requirements.get('changes') or not requirements.get('preserve') or requirements.get('open_questions', []):
        raise ValueError('Resolve the intended changes, preservation scope, and consequential open questions first.')
    facts = analysis.get('facts', [])
    ids = [fact.get('id') for fact in facts]
    if not facts or any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)):
        raise ValueError('Provide uniquely identified source facts and user requirements.')
    by_id = dict(zip(ids, facts))
    required = {f['id'] for f in facts if f.get('required')}
    for fact in facts:
        if fact.get('origin') not in ('observed', 'user_provided', 'inferred', 'unknown'):
            raise ValueError('Facts must distinguish observed, user_provided, inferred and unknown origins.')
        if fact['origin'] == 'observed' and not fact.get('evidence'):
            raise ValueError('Observed facts must identify actually inspected evidence.')
        if fact['id'] in required and fact['origin'] in ('inferred', 'unknown'):
            raise ValueError('Resolve critical unknown facts instead of compiling guesses as source facts.')
    edits = analysis.get('edits', [])
    if not edits:
        raise ValueError('Provide source-to-target edits before writing the model prompt.')
    for edit in edits:
        if not all(edit.get(k) for k in ('source_identifier', 'operation', 'target', 'fact_ids')):
            raise ValueError('Each edit needs a source identifier/region, operation, target, and fact references.')
        for fact_id in edit['fact_ids']:
            if fact_id not in by_id:
                raise ValueError(f'Edit cites unknown fact: {fact_id}')
            required.add(fact_id)
            if by_id[fact_id]['origin'] in ('inferred', 'unknown'):
                raise ValueError(f'Edit depends on unresolved fact: {fact_id}')
    coverage = {}
    for binding in document.get('bindings', []):
        fact_id, section, quote = (binding.get(k) for k in ('fact_id', 'section', 'quote'))
        if fact_id not in by_id or section not in sections or not isinstance(quote, str) or not quote.strip() or quote not in sections[section]:
            raise ValueError('Each fact binding must name a known fact, an official section, and an exact nonempty output quote.')
        coverage.setdefault(fact_id, []).append({'section': section, 'quote': quote})
    missing = required - coverage.keys()
    if missing:
        raise ValueError('Important information has no actual model-text landing: ' + ', '.join(sorted(missing)))
    prompt = '\n\n'.join(name + ':\n' + sections[name].strip() for name in SECTIONS) + '\n'
    report = validate(prompt, request)
    if not report['valid']:
        raise ValueError('Prompt/parameter validation failed: ' + '; '.join(report['errors']))
    refs = request['references']
    anchors = analysis.get('anchors', [])
    if len(anchors) != len(refs) or [a.get('picture') for a in anchors] != [r['picture'] for r in refs]:
        raise ValueError('Anchor plan must match every actual connected reference image.')
    for anchor, ref in zip(anchors, refs):
        if anchor.get('status') != 'ready' or anchor.get('target_file') != ref.get('file'):
            raise ValueError('Prepare actual target images; planned or mismatched anchors are not connected references.')
        relative_input(ref['file'])
    relative_input(request.get('source', {}).get('file'))
    literals = {'prompt': prompt, 'pins': report['pins_csv'], 'frames': request['frames'],
                'short_edge': request.get('short_edge', 480)}
    report.update(fact_bindings=coverage, visual_review='Declared by the analyst; not automatically verified',
                  semantic_review='Exact quote linkage checked; meaning still requires human review',
                  graph_ready=False, render_verified=False)
    return prompt, literals, report


def connect_native_adapter(graph, inputs, request):
    """Verify the actual pad/trim topology before accepting an unpadded source."""
    def node(link, kind, slot=0):
        if (not isinstance(link, list) or len(link) != 2 or link[1] != slot
                or str(link[0]) not in graph or graph[str(link[0])].get('class_type') != kind):
            raise ValueError('Native adapter graph connection mismatch: ' + kind)
        return str(link[0]), graph[str(link[0])]['inputs']

    def equal(a, b, message):
        if a != b:
            raise ValueError('Native adapter graph mismatch: ' + message)

    crop_id, crop = node(inputs.get('source'), 'ImageFromBatch')
    _, joined = node(crop.get('image'), 'ImageBatch')
    loader_id, loader = node(joined.get('image1'), 'VHS_LoadVideoFFmpeg')
    _, repeat = node(joined.get('image2'), 'RepeatImageBatch')
    _, last = node(repeat.get('image'), 'ImageFromBatch')
    equal(last.get('image'), [loader_id, 0], 'last frame must come from the unpadded loader')
    equal((last.get('batch_index'), last.get('length')), (-1, 1), 'extract exactly the final real frame')
    g_id, g = node(crop.get('length'), 'ComfyMathExpression', 1)
    equal(g.get('expression'), 'max(90, 5 + 17 * ceil((a - 5) / 17)) if 1 <= a <= 345 else 1 / 0', 'legal ceil expression with a 345-frame guard')
    n_id, count = node(g.get('values.a'), 'GetImageSize', 2)
    equal(count.get('image'), [loader_id, 0], 'measure real input length')
    _, padding = node(repeat.get('amount'), 'ComfyMathExpression', 1)
    equal((padding.get('expression'), padding.get('values.a'), padding.get('values.b')),
          ('max(1, a - b)', [g_id, 1], [n_id, 2]), 'padding count')
    equal(crop.get('batch_index'), 0, 'retain the first G frames')
    equal(inputs.get('frames'), [g_id, 1], 'official frames must use automatic G')
    outputs = [n['inputs'] for n in graph.values() if n.get('class_type') == 'CreateVideo']
    if len(outputs) != 1:
        raise ValueError('Native template must contain exactly one verified CreateVideo output.')
    _, out_crop = node(outputs[0].get('images'), 'ImageFromBatch')
    node(out_crop.get('image'), 'VAEDecode')
    equal((out_crop.get('batch_index'), out_crop.get('length')), (0, [n_id, 2]), 'output must trim to real N')
    _, sound = node(outputs[0].get('audio'), 'TrimAudioDuration')
    node(sound.get('audio'), 'VAEDecodeAudio')
    _, seconds = node(sound.get('duration'), 'ComfyMathExpression')
    equal((seconds.get('expression'), seconds.get('values.a')), ('a / 24', [n_id, 2]), 'audio content duration')
    equal(sound.get('start_index'), 0, 'audio trim starts at zero')
    equal(outputs[0].get('fps'), 24, 'output frame rate')
    loader.update(video=relative_input(request['source']['file']), force_rate=24,
                  custom_width=0, custom_height=0, frame_load_cap=0, start_time=0, format='None')
    if 'vae' in loader or 'meta_batch' in loader:
        raise ValueError('Native loader must emit a complete IMAGE batch, without a VAE/meta_batch connection.')
    return [loader_id, 2]


def connect_api(template, request, literals):
    graph = copy.deepcopy(template)
    found = [(key, value) for key, value in graph.items() if value.get('class_type') == 'RemakeConditioning']
    if len(found) != 1:
        raise ValueError('Use a real API graph containing exactly one RemakeConditioning node.')
    _, conditioning = found[0]
    inputs = conditioning['inputs']

    def upstream(link, class_type):
        if not isinstance(link, list) or len(link) != 2 or link[0] not in graph or graph[link[0]].get('class_type') != class_type:
            raise ValueError('Template connection does not match the verified official adapter: ' + class_type)
        return link[0], graph[link[0]]

    native = request.get('frame_adapter') == 'native_tail_pad_trim_v1'
    if native:
        audio_link = connect_native_adapter(graph, inputs, request)
    else:
        component_id, components = upstream(inputs.get('source'), 'GetVideoComponents')
        _, loader = upstream(components['inputs'].get('video'), 'LoadVideo')
        loader['inputs']['file'] = relative_input(request['source']['file'])
        audio_link = [component_id, 1]
    if request['audio'] == 'preserve_source':
        inputs['audio'] = audio_link
    else:
        inputs.pop('audio', None)
    next_id = max((int(k) for k in graph if k.isdigit()), default=0) + 1
    for n in range(1, 5):
        key = f'ref_{n}'
        if n > len(request['references']):
            inputs.pop(key, None)
            continue
        if key in inputs:
            _, image = upstream(inputs[key], 'LoadImage')
        else:
            node_id = str(next_id); next_id += 1
            image = {'class_type': 'LoadImage', 'inputs': {}}
            graph[node_id] = image
            inputs[key] = [node_id, 0]
        image['inputs']['image'] = relative_input(request['references'][n - 1]['file'])
    for model in graph.values():
        for key in ('unet_name', 'lora_name'):
            value = model.get('inputs', {}).get(key, '')
            if isinstance(value, str) and 'viggle_remake_' in value and f'viggle_remake_{request["mode"]}' not in value:
                raise ValueError('Template uses the other Remake mode; supply a matching template.')
    inputs.update({k: v for k, v in literals.items() if not (native and k == 'frames')})
    schema = read(Path(__file__).resolve().parent.parent / 'references/node-contract.json')
    missing = set(schema['inputs']['required']) - inputs.keys()
    if missing:
        raise ValueError('Template is missing required node inputs: ' + ', '.join(sorted(missing)))
    for name in ('clip', 'vae', 'audio_vae'):
        link = inputs[name]
        if not isinstance(link, list) or len(link) != 2 or link[0] not in graph:
            raise ValueError('Template is missing a real model connection: ' + name)
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('analysis', 'sections', 'request', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--api-template', type=Path)
    args = parser.parse_args()
    try:
        analysis, sections, request = (read(path) for path in (args.analysis, args.sections, args.request))
        prompt, literals, report = prepare(analysis, sections, request)
        schema = read(Path(__file__).resolve().parent.parent / 'references/node-contract.json')
        allowed = set(schema['inputs']['required']) | set(schema['inputs']['optional'])
        if not set(literals) <= allowed:
            raise ValueError('Compiled input is absent from the official node schema snapshot.')
        graph = connect_api(read(args.api_template), request, literals) if args.api_template else None
        report['graph_ready'] = graph is not None
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / 'prompt.txt').write_text(prompt, encoding='utf-8')
        outputs = {'conditioning_inputs.json': literals, 'request.json': request, 'delivery_report.json': report}
        if graph is not None:
            outputs['api.json'] = graph
        for name, data in outputs.items():
            (args.output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print('Delivery not compiled: ' + str(exc))
        return 1
    print('Compiled official prompt/node inputs. No media uploaded and no render queued.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
