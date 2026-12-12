"""Recover interrupted jobs only when the single application worker starts."""


def post_worker_init(worker):
    from .accounts import db
    from .web import app
    from .workspace import recover

    with app.app_context():
        recover(db())
