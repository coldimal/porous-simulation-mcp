"""MOFFlow-2 sequence generation and structure prediction."""


def install(app):
    from porous.modules.design.inference import install as register

    register(app, "mofflow2")
