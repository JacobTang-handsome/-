try:
    from celery import shared_task  # type: ignore
except ImportError:
    def shared_task(*decorator_args, **decorator_kwargs):
        def _decorate(func):
            return func

        if decorator_args and callable(decorator_args[0]) and len(decorator_args) == 1 and not decorator_kwargs:
            return decorator_args[0]
        return _decorate
