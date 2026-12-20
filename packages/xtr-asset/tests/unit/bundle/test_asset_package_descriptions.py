from __future__ import annotations

from xtr_asset.bundle import AssetPackageDescriptions, PackageConfig


def test_it_holds_each_package_by_name_in_the_order_configured() -> None:
    app = PackageConfig(url_prefix="/build")
    cdn = PackageConfig(base_urls=("https://cdn.example.com",))

    descriptions = AssetPackageDescriptions((("app", app), ("cdn", cdn)))

    assert descriptions.packages == (("app", app), ("cdn", cdn))
