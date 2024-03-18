from jinja2 import Environment, BaseLoader

from ..utils.dict_object import to_object


def translate_expr(expr, context, e_resp=None):
    """translate_expr Translates a jinja2 template string based on lookup into context etc.

    Args:
        expr (String): The jinja2 template string
        context (Dict|Object): The context for lookups etc.
        e_resp (ExecutionResponse): Response from last execution

    Returns:
        [type]: [description]
    """
    rtemplate = Environment(loader=BaseLoader()).from_string(expr)

    data = {}
    if isinstance(context, dict):
        data['ctx'] = to_object(context)
    else:
        data['ctx'] = context

    data['result'] = e_resp

    return rtemplate.render(**data)
