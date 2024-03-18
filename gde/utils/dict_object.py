"""Code for treating dicts as objects and vice versa."""


class DictObject(object):
    """Treat a dict as an object."""

    def _to_dict(self, include_callables=False, use_obj=None):
        """Convert to dictionary."""
        d = {}
        if use_obj is None:
            use_obj = self

        for p in dir(use_obj):
            v = getattr(use_obj, p)
            if p.startswith('_'):
                continue
            if callable(v) and include_callables is False:
                continue

            if isinstance(v, self.__class__):
                d[p] = v._to_dict()
            else:
                d[p] = v

        return d

    def __repr__(self):
        """Object representation."""
        return '<DictObject(' + str(self._to_dict()) + ')'

    def __str__(self):
        """Object's string representation."""
        return self.__repr__()


def to_object(dict_in, recursive=True):
    """Convert a dict to a DictObject instance."""
    obj = DictObject()

    for k, v in dict_in.items():
        if recursive and isinstance(v, dict):
            setattr(obj, k, to_object(v))
        else:
            setattr(obj, k, v)

    return obj
