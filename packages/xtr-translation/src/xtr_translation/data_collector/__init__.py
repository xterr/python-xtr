"""The profiler panel's collector: every message a profiled request translated.

Imported only while the http kernel's profiler is on, which proves xtr-http-kernel installed.
"""

from __future__ import annotations

from .translation_data_collector import TranslationDataCollector

__all__ = ["TranslationDataCollector"]
