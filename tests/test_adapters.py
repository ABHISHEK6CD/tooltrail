import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from tooltrail.adapters import Recorder, from_messages, http_agent, load_agent, run_agent, to_run


def test_to_run_reads_text_and_dicts():
    assert to_run("hello").output == "hello"
    run = to_run({"reply": "done", "tools_used": ["get_order"], "action": "reply", "cost": 0.2})
    assert (run.output, run.tool_names, run.meta, run.cost) == ("done", ["get_order"], {"action": "reply"}, 0.2)


def test_to_run_reads_openai_style_tool_calls():
    run = to_run({"output": {"ok": True}, "tool_calls": [{"function": {"name": "f", "arguments": '{"x": 1}'}}]})
    assert run.output == '{"ok": true}'
    assert run.tool_calls[0].name == "f" and run.tool_calls[0].args == {"x": 1}


def test_recorder_keeps_arguments_and_defaults():
    def search(query, limit=5):
        return []

    rec = Recorder()
    rec.tool(search)("refund rules")
    assert rec.result("ok").tool_calls[0].args == {"query": "refund rules", "limit": 5}


def test_from_messages_reads_langchain_style_messages():
    class Message:
        def __init__(self, content, tool_calls=None):
            self.content, self.tool_calls = content, tool_calls or []

    messages = [Message("hi"),
                Message("", [{"name": "get_order", "args": {"order_id": "ORD-1"}}]),
                Message([{"type": "text", "text": "Your order "}, {"type": "text", "text": "is on the way"}])]
    run = from_messages(messages)
    assert run.output == "Your order is on the way"
    assert run.tool_calls[0].args == {"order_id": "ORD-1"}


def test_load_agent_finds_async_functions_next_to_the_yaml(tmp_path):
    (tmp_path / "echo_agent.py").write_text("async def run(text):\n    return {'output': text.upper()}\n",
                                            encoding="utf-8")
    assert load_agent("echo_agent:run", base_dir=tmp_path)("hi").output == "HI"


def test_http_agent_posts_the_message():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = json.dumps({"reply": f"got {body['message']}", "tool_calls": ["lookup"]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = http_agent(f"http://127.0.0.1:{server.server_port}/chat")("ping")
        assert run.output == "got ping" and run.tool_names == ["lookup"]
    finally:
        server.shutdown()


def test_run_agent_times_the_call():
    run = run_agent(lambda text: text.upper(), "hi")
    assert run.output == "HI" and run.seconds >= 0
