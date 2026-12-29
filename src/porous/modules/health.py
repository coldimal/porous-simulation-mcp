"""Report enabled profiles, detected engines and setup guidance through health_check.

An installed engine may still be unavailable when its version is unsupported.
"""

from porous import __version__
from porous.modules import engines as eng
from porous.modules.util.common import LIMIT, SPEC, VERSION


class Health:
    def health(self):
        from porous.modules.catalog import CHARGE_REASON

        engines = eng.inventory(self.adsorption)
        for row in engines:
            if row["name"] == "raspa3":
                if self.adsorption and row["installed"] and not row["available"]:
                    row["reason"] = (
                        "Unsupported RASPA3 version. Verified text parser requires 3.0.28."
                    )
                row.update(
                    assignment_verified=False,
                    assignment_reason=CHARGE_REASON,
                    setup="Install RASPA3 CLI. Set RASPA3_BIN and RASPA3_DATA (directory containing examples).",
                )
            elif row["name"] == "graspa":
                row.update(
                    reason="GPU adapter not verified. No fallback.",
                    setup="Install gRASPA and configure GRASPA_BIN.",
                )
            if not row["available"] and row["name"] in ("mofchecker", "zeopp", "mofid"):
                row["setup"] = {
                    "mofchecker": "Set MOFCHECKER_PYTHON to an interpreter with MOFChecker.",
                    "zeopp": "Install Zeo++ and set ZEO_NETWORK to its network binary.",
                    "mofid": "Set POROUS_DEPS and run scripts/build_mofid.sh.",
                }[row["name"]]
        from porous.core.capabilities import capability
        engines.extend(capability(pkg) for pkg in self.packages)
        return dict(
            server_version=__version__,
            protocol_version=VERSION,
            mcp_spec_version=SPEC,
            profiles_enabled=["core"]
            + (["adsorption"] if self.adsorption else [])
            + (["analysis"] if self.analysis else [])
            + list(self.packages)
            + (["validation"] if self.testing else []),
            engines=engines,
            capabilities=dict(
                material_classes=["mof", "cof"],
                async_jobs="submit_job" in self.tools,
                prepared_job_ttl_hours=24,
                structured_content_max_bytes=LIMIT,
                lazy_discovery=self.lazy,
                validation_only=self.testing,
            ),
        )
