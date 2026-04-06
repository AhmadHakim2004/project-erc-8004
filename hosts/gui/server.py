import asyncio
import json
import traceback
from uuid import uuid4

import httpx

from a2a.client import A2ACardResolver, ClientFactory, ClientConfig
from a2a.types.a2a_pb2 import (
    Message,
    Part,
    Role,
    SendMessageRequest,
)
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from google.protobuf.json_format import MessageToDict


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

async def result_generator(url, message_text, context_id=None):
    """Send message to agent and yield SSE events in the format the GUI JS expects."""
    try:
        httpx_client = httpx.AsyncClient(timeout=600)
        config = ClientConfig(streaming=False, httpx_client=httpx_client)
        client = await ClientFactory.connect(url, client_config=config)

        msg = Message(role=Role.ROLE_USER, message_id=str(uuid4()))
        if context_id:
            msg.context_id = context_id
        msg.parts.append(Part(text=message_text))

        request = SendMessageRequest(message=msg)

        async for stream_response, task in client.send_message(request):
            resp_dict = MessageToDict(stream_response, preserving_proto_field_name=True)

            # Extract context ID for JS conversation tracking
            ctx = (task.context_id if task else None) or context_id or ''

            # Extract text from response (check task artifacts and status)
            text = ''
            t = resp_dict.get('task') or resp_dict
            for artifact in t.get('artifacts', []):
                for part in artifact.get('parts', []):
                    if isinstance(part, dict) and part.get('text'):
                        text = part['text']
            if not text:
                for part in (t.get('status', {}).get('message', {}).get('parts', []) or []):
                    if isinstance(part, dict) and part.get('text'):
                        text = part['text']

            if text:
                # Format app.js expects: {kind: "artifact-update", artifact: {parts: [{text}]}}
                event = {
                    'kind': 'artifact-update',
                    'contextId': ctx,
                    'artifact': {'parts': [{'text': text}]},
                    '_raw': resp_dict,
                }
            else:
                event = {'kind': 'status-update', 'contextId': ctx, '_raw': resp_dict}

            yield f'data: {json.dumps(event)}\n\n'

    except Exception as e:
        print(f'Error communicating with agent: {e}')
        traceback.print_exc()
        yield f'data: {json.dumps({"error": str(e)})}\n\n'


@app.post('/')
async def proxy_request(request: Request):
    try:
        data = await request.json()
        url = data.get('url')
        body = data.get('body', {})

        # Case 1: Send a message
        if 'message' in body and body.get('message'):
            parts = body.get('message', {}).get('parts', [])
            if not parts or not parts[0].get('text'):
                raise ValueError('Message text not found in request')
            message_text = parts[0]['text']
            context_id = body.get('context_id')

            return StreamingResponse(
                result_generator(url, message_text, context_id),
                media_type='text/event-stream',
            )

        # Case 2: Fetch the agent card
        async with httpx.AsyncClient(timeout=30) as httpx_client:
            card_resolver = A2ACardResolver(httpx_client, url)
            card = await card_resolver.get_agent_card()
            card_dict = MessageToDict(card, preserving_proto_field_name=True)
            return JSONResponse(content=card_dict)

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={'error': str(e)}, status_code=500)


app.mount('/', StaticFiles(directory='gui', html=True), name='static')
