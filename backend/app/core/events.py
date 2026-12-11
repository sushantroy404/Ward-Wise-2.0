import logging
from typing import Any, Callable, Dict, List

logger = logging.getLogger("wardwise.events")


class DomainEventBus:
    """In-process asynchronous domain event bus and notification emitter.

    Used by Person 1 (core posts/reactions), Person 2 (communities/events RSVPs),
    and Person 3 (official notice alerts, AI analysis completions).
    """

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Callable[[str, Dict[str, Any]], Any]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[str, Dict[str, Any]], Any]) -> None:
        """Register a callback for an event type or '*' for all events."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    async def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Emit an event to all registered synchronous or asynchronous subscribers."""
        handlers = list(self._subscribers.get(event_type, []))
        wildcards = list(self._subscribers.get("*", []))
        all_handlers = handlers + wildcards

        for handler in all_handlers:
            try:
                res = handler(event_type, payload)
                if hasattr(res, "__await__"):
                    await res
            except Exception as e:
                logger.error(f"Error in event handler for '{event_type}': {e}", exc_info=True)


event_bus = DomainEventBus()
