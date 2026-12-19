"""The asset packages, by name: how the URLs of the files a build wrote are made.

There is no package until one is named here, and every path is left as it is,
at the application's root. The lines below name a Vite build in
``frontend/dist``: the manifest an entry is looked up in, so its URL is the file
the build wrote for it; the directory those files are in; the path they are
served under; that browsers may keep them for good, since their names change
with their content; and the dev server used while developing.
"""

from __future__ import annotations

from xtr_asset.bundle import AssetConfig
from xtr_dependency_injection import configure

# from xtr_asset.bundle import PackageConfig

__all__ = ["asset"]


@configure
def asset() -> AssetConfig:
    """No package yet."""
    return AssetConfig(
        # packages={
        #     "app": PackageConfig(
        #         manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
        #         root="%kernel.project_dir%/frontend/dist",
        #         url_prefix="/build",
        #         cache="immutable",
        #         dev_server="http://localhost:5173",
        #     ),
        # },
    )
