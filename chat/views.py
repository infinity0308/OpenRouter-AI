import json
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods

from .models import APISettings, AIModel, Conversation, Message


def index(request):
    last = Conversation.objects.first()
    if last:
        return redirect('conversation', conv_id=last.id)
    return redirect('new_conversation')


def new_conversation(request):
    conv = Conversation.objects.create()
    return redirect('conversation', conv_id=conv.id)


def conversation(request, conv_id):
    import json as _json
    conv = get_object_or_404(Conversation, id=conv_id)
    s = APISettings.get()
    msgs = list(conv.messages.all())
    active_model = s.active_model or AIModel.get_default()
    messages_json = _json.dumps([
        {
            'id': str(m.id),
            'role': m.role,
            'content': m.content,
            'reasoning': m.get_reasoning_details(),
        }
        for m in msgs
    ], ensure_ascii=False)
    return render(request, 'chat/chat.html', {
        'conv': conv,
        'conversations': Conversation.objects.all(),
        'messages': msgs,
        'messages_json': messages_json,
        'settings': s,
        'active_model': active_model,
        'active_model_name_json': _json.dumps(active_model.display_name if active_model else 'AI'),
    })


@require_http_methods(['POST'])
def delete_conversation(request, conv_id):
    get_object_or_404(Conversation, id=conv_id).delete()
    return redirect('index')


@csrf_exempt
@require_http_methods(['POST'])
def rename_conversation(request, conv_id):
    conv = get_object_or_404(Conversation, id=conv_id)
    try:
        body = json.loads(request.body)
        title = body.get('title', '').strip()
        if title:
            conv.title = title[:200]
            conv.save(update_fields=['title'])
        return JsonResponse({'ok': True, 'title': conv.title})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def settings_page(request):
    s = APISettings.get()
    models = AIModel.objects.all()
    saved = False

    if request.method == 'POST':
        action = request.POST.get('action', 'save_settings')

        if action == 'save_settings':
            key      = request.POST.get('api_key', '').strip()
            model_id = request.POST.get('active_model', '').strip()
            reasoning = request.POST.get('reasoning_enabled') == 'on'
            system_prompt = request.POST.get('system_prompt', '')
            s.openrouter_api_key = key
            s.reasoning_enabled  = reasoning
            s.system_prompt      = system_prompt
            if model_id:
                try:
                    s.active_model = AIModel.objects.get(pk=model_id)
                except AIModel.DoesNotExist:
                    pass
            s.save()
            saved = True

        elif action == 'add_model':
            display  = request.POST.get('new_display_name', '').strip()
            mstring  = request.POST.get('new_model_string', '').strip()
            notes    = request.POST.get('new_notes', '').strip()
            reason   = request.POST.get('new_supports_reasoning') == 'on'
            make_def = request.POST.get('new_is_default') == 'on'
            if display and mstring:
                AIModel.objects.get_or_create(
                    model_string=mstring,
                    defaults=dict(
                        display_name=display, notes=notes,
                        supports_reasoning=reason, is_default=make_def,
                        order=AIModel.objects.count(),
                    )
                )
            models = AIModel.objects.all()

        elif action == 'delete_model':
            model_id = request.POST.get('model_id', '').strip()
            if model_id:
                AIModel.objects.filter(pk=model_id).delete()
                s.refresh_from_db()
                if not s.active_model_id:
                    s.active_model = AIModel.get_default()
                    s.save(update_fields=['active_model'])
            models = AIModel.objects.all()

        elif action == 'set_default':
            model_id = request.POST.get('model_id', '').strip()
            if model_id:
                try:
                    m = AIModel.objects.get(pk=model_id)
                    m.is_default = True
                    m.save()
                except AIModel.DoesNotExist:
                    pass
            models = AIModel.objects.all()

        return redirect('settings') if not saved else render(
            request, 'chat/settings.html',
            {'settings': s, 'models': models, 'saved': True}
        )

    return render(request, 'chat/settings.html', {
        'settings': s, 'models': models, 'saved': saved,
    })


@csrf_exempt
@require_http_methods(['POST'])
def send_message(request, conv_id):
    conv = get_object_or_404(Conversation, id=conv_id)
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    user_text = (body.get('message') or '').strip()
    if not user_text:
        return JsonResponse({'error': 'Empty message'}, status=400)

    s = APISettings.get()
    if not s.openrouter_api_key:
        return JsonResponse(
            {'error': 'No API key saved. Go to Settings and add your OpenRouter key.'},
            status=400
        )

    Message.objects.create(conversation=conv, role='user', content=user_text)
    if conv.messages.filter(role='user').count() == 1:
        conv.auto_title()

    model_string  = s.get_model_string()
    use_reasoning = s.get_reasoning()

    # Build message list — prepend system prompt if set
    api_messages = []
    if s.system_prompt and s.system_prompt.strip():
        api_messages.append({'role': 'system', 'content': s.system_prompt.strip()})

    for msg in conv.messages.all():
        entry = {'role': msg.role, 'content': msg.content}
        # Only pass reasoning_details back for models that support it
        if msg.role == 'assistant' and use_reasoning:
            rd = msg.get_reasoning_details()
            if rd:
                entry['reasoning_details'] = rd
        api_messages.append(entry)

    payload = {'model': model_string, 'messages': api_messages}
    # Only send reasoning flag for models that explicitly support it
    if use_reasoning:
        payload['reasoning'] = {'enabled': True}

    headers = {
        'Authorization': f'Bearer {s.openrouter_api_key}',
        'Content-Type': 'application/json',
        # Required by OpenRouter — especially for free-tier (:free) models
        'HTTP-Referer': 'http://localhost:8000',
        'X-Title': 'AI Chat',
    }

    try:
        resp = requests.post(
            'https://openrouter.ai/api/v1/chat/completions',
            headers=headers,
            json=payload,
            timeout=120,
        )
    except requests.exceptions.Timeout:
        return JsonResponse({'error': 'Request timed out. Try again.'}, status=504)
    except requests.exceptions.RequestException as e:
        return JsonResponse({'error': f'Network error: {str(e)}'}, status=502)

    # Always parse the body first so we can return a useful error message
    try:
        data = resp.json()
    except Exception:
        return JsonResponse(
            {'error': f'OpenRouter returned {resp.status_code} with non-JSON body'},
            status=502
        )

    if not resp.ok:
        # Extract the most useful error message from OpenRouter's error envelope
        err = data.get('error', {})
        if isinstance(err, dict):
            msg_text = err.get('message') or err.get('code') or str(err)
        else:
            msg_text = str(err) or data.get('message', f'HTTP {resp.status_code}')
        if resp.status_code == 404 and ("data policy" in msg_text.lower() or "guardrail" in msg_text.lower()):
            msg_text = ("Free model blocked by your OpenRouter privacy settings. Fix: openrouter.ai/settings/privacy → enable Training, API logging, and free-model publication; turn off ZDR-only.")
        return JsonResponse({"error": msg_text}, status=400)

    if 'error' in data:
        err = data['error']
        msg_text = err.get('message', str(err)) if isinstance(err, dict) else str(err)
        return JsonResponse({'error': msg_text}, status=400)

    try:
        message       = data['choices'][0]['message']
        content       = message.get('content') or ''
        reasoning_det = message.get('reasoning_details')
    except (KeyError, IndexError) as e:
        return JsonResponse({'error': f'Unexpected response structure: {e}'}, status=502)

    asst_msg = Message(conversation=conv, role='assistant', content=content)
    asst_msg.set_reasoning_details(reasoning_det)
    asst_msg.save()
    conv.save(update_fields=['updated_at'])

    return JsonResponse({
        'content': content,
        'reasoning_details': reasoning_det,
        'message_id': str(asst_msg.id),
        'conv_title': conv.title,
    })