import functools

from app.api.state import build_state
from app.main import create_app
from tests.fakes.routed_chat import routed_models

app = create_app(
    state_factory=functools.partial(build_state, routed_models),
    cors_origins=["http://localhost:3000"],
)
