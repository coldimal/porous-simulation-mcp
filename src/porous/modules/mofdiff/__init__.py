"""MOFDiff latent sampling and property optimization."""


def install(app):
    from porous.modules.design.inference import install as register

    register(app, "mofdiff")
