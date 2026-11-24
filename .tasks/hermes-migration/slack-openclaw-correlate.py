"""Remote stdin helper: read-only exact-nonce OpenClaw metadata correlation."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

queries = json.load(sys.stdin)
base = Path('/home/engineer/.openclaw')


def connect(path):
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=10)
    connection.execute('PRAGMA query_only=ON')
    connection.row_factory = sqlite3.Row
    return connection


def redact(value):
    text = json.dumps(value)
    text = re.sub(r'xox[bpcsa]-[A-Za-z0-9-]{12,}', '<REDACTED_CREDENTIAL>', text)
    return json.loads(text)


state = connect(base / 'state/openclaw.sqlite')
results = []
for query in queries:
    agent, nonce = query['account_id'], query['nonce']
    item = {'account_id': agent, 'nonce': nonce}
    try:
        rows = state.execute('SELECT event_id,channel_id,account_id,status,lane_key,received_at,completed_at,failed_reason FROM channel_ingress_events WHERE account_id=? AND (instr(payload_json,?)>0 OR instr(metadata_json,?)>0)', (agent, nonce, nonce)).fetchall()
        item['matching_ingress_metadata'] = [dict(row) for row in rows]
    except Exception as error:
        item['ingress_error_type'] = type(error).__name__
    path = base / 'agents' / agent / 'agent/openclaw-agent.sqlite'
    item['agent_database_exists'] = path.exists()
    if path.exists():
        db = connect(path)
        try:
            rows = db.execute('SELECT session_id,message_id,role,timestamp,text FROM session_transcript_fts WHERE instr(text,?)>0 LIMIT 30', (nonce,)).fetchall()
            matches = []
            for row in rows:
                record = {key: row[key] for key in ('session_id', 'message_id', 'role', 'timestamp')}
                record['text_exact_nonce'] = row['text'].strip() == nonce
                record['text_sha256'] = hashlib.sha256(row['text'].encode()).hexdigest()
                matches.append(record)
            item['matching_indexed_transcript_metadata'] = matches
            sessions = sorted({row['session_id'] for row in matches})
            item['matching_sessions'] = []
            for session in sessions:
                row = db.execute('SELECT session_id,session_key,channel,account_id,primary_conversation_id,model_provider,model,status,transcript_updated_at FROM session_windows WHERE session_id=?', (session,)).fetchone()
                if row:
                    item['matching_sessions'].append(dict(row))
            events = db.execute('SELECT session_id,seq,event_json,created_at,message_role FROM transcript_events WHERE instr(event_json,?)>0 LIMIT 30', (nonce,)).fetchall()
            metadata = []
            for row in events:
                event = json.loads(row['event_json'])
                message = event.get('message', {})
                metadata.append({'session_id': row['session_id'], 'seq': row['seq'],
                    'created_at': row['created_at'], 'role': row['message_role'] or message.get('role'),
                    'event_id': event.get('id'), 'provider': message.get('provider'),
                    'model': message.get('model'), 'stop_reason': message.get('stopReason')})
            item['matching_plain_transcript_metadata'] = metadata
            item['matched_turn_tool_metadata'] = []
            for session in sessions:
                user_seqs = [event['seq'] for event in metadata if event['session_id'] == session and event['role'] == 'user']
                assistant_seqs = [event['seq'] for event in metadata if event['session_id'] == session and event['role'] == 'assistant']
                if not user_seqs or not assistant_seqs:
                    continue
                start, end = min(user_seqs), max(assistant_seqs)
                turn = db.execute('SELECT seq,event_json FROM transcript_events WHERE session_id=? AND seq BETWEEN ? AND ?', (session, start, end)).fetchall()
                calls, tool_results = [], 0
                for event_row in turn:
                    if not event_row['event_json']:
                        continue
                    event = json.loads(event_row['event_json'])
                    message = event.get('message', {})
                    if message.get('role') in ('toolResult', 'tool'):
                        tool_results += 1
                    content = message.get('content', [])
                    if isinstance(content, list):
                        calls.extend(part.get('name', part.get('type')) for part in content if isinstance(part, dict) and part.get('type') in ('toolCall', 'tool_use', 'function_call'))
                item['matched_turn_tool_metadata'].append({'session_id': session, 'first_user_seq': start, 'final_assistant_seq': end,
                    'plain_event_coverage_complete': all(row['event_json'] for row in turn),
                    'tool_call_count': len(calls), 'tool_names': calls, 'tool_result_count': tool_results})
            rows = db.execute('SELECT operation_id,source_session_key,status,platform_message_id,reply_to_id,reply_thread_id,created_at,updated_at FROM conversation_deliveries WHERE instr(reply_text,?)>0 LIMIT 30', (nonce,)).fetchall()
            item['matching_delivery_metadata'] = [dict(row) for row in rows]
            roles = {row['role'] for row in matches}
            item['indexed_user_and_assistant_nonce_match'] = 'user' in roles and 'assistant' in roles
        except Exception as error:
            item['agent_query_error_type'] = type(error).__name__
        db.close()
    results.append(item)
state.close()
print(json.dumps(redact({'method': 'SQLite mode=ro + PRAGMA query_only=ON; exact nonce search; metadata/hash output only',
                         'scope': 'OpenClaw only; no Hermes access', 'results': results, 'unrelated_message_bodies_output': 0})))
