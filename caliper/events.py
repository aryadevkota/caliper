"""Cooperative cancellation and public, allowlisted tool-activity notifications."""
from contextvars import ContextVar
from typing import Callable
from threading import Event

class AgentCancelled(Exception):
    pass

cancel_event: ContextVar[Event | None] = ContextVar('caliper_cancel', default=None)
activity_sink: ContextVar[Callable[[dict], None] | None] = ContextVar('caliper_activity', default=None)

def checkpoint():
    flag = cancel_event.get()
    if flag is not None and flag.is_set():
        raise AgentCancelled('Request cancelled')

def announce(tool: str, state: str = 'completed'):
    # Do not publish prompts, model thoughts, arguments, raw observations or secrets.
    checkpoint()
    from caliper.tools import TOOLS
    sink = activity_sink.get()
    if sink and tool in TOOLS and state in ('running','completed','rejected','failed'):
        sink({'type':'tool','tool':tool,'state':state})

class ActivityTrace(list):
    def append(self, item):
        checkpoint()
        super().append(item)
        name = item.get('tool_name')
        if name:
            obs = str(item.get('observation') or '')
            state = 'rejected' if obs.startswith(('SECURITY BLOCKED','Invalid or missing','Expected ')) else 'failed' if obs.startswith(('ERROR','MachineNotFound')) else 'completed'
            announce(name, state)
