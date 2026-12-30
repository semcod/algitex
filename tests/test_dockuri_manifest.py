from __future__ import annotations

import importlib
import json
import sys
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
PKG_DIR = SRC_DIR / "algitex"
MANIFEST_PATH = SRC_DIR / "dockuri.json"

EXPECTED_OPERATION_IDS = {
    "classify_algitex_message",
    "normalise_algitex_model_name",
    "strip_algitex_code_fences",
    "sanitize_algitex_constant_name",
    "validate_algitex_python",
    "extract_algitex_first_int",
}
ALLOWED_EFFECTS = {"pure", "read"}


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            msg = f"Duplicate JSON key: {key}"
            raise ValueError(msg)
        result[key] = value
    return result


def _load_manifest() -> dict[str, Any]:
    raw = MANIFEST_PATH.read_text(encoding="utf-8")
    data = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    if not isinstance(data, dict):
        msg = "Manifest root must be a JSON object"
        raise TypeError(msg)
    return data


def _resolve_runtime_ref(runtime_ref: str) -> Callable[..., Any]:
    rel_path, attr_name = runtime_ref.split(":", 1)
    target = (ROOT / rel_path).resolve()
    pkg_root = PKG_DIR.resolve()
    src_root = SRC_DIR.resolve()
    if not target.is_relative_to(pkg_root) or not target.is_file():
        msg = f"runtimeRef outside src/algitex/ or missing: {runtime_ref}"
        raise AssertionError(msg)
    module_name = ".".join(target.relative_to(src_root).with_suffix("").parts)
    module = importlib.import_module(module_name)
    fn = getattr(module, attr_name)
    if not callable(fn):
        msg = f"runtimeRef target is not callable: {runtime_ref}"
        raise TypeError(msg)
    return cast(Callable[..., Any], fn)


class TestDockuriManifest(unittest.TestCase):
    def test_manifest_is_closed_pure_and_non_authoritative(self) -> None:
        manifest = _load_manifest()
        self.assertEqual(manifest.get("schema"), "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest.get("app"), "semcod-algitex")
        self.assertEqual(manifest.get("repository"), "https://github.com/semcod/algitex")
        self.assertEqual(manifest.get("authority"), "catalog_only_no_execution_grant")
        self.assertIs(manifest.get("grants_execution_authority"), False)

        operations = manifest.get("operations")
        self.assertIsInstance(operations, list)
        assert isinstance(operations, list)
        self.assertEqual(len(operations), 6)

        seen_ids: set[str] = set()
        seen_uris: set[str] = set()
        for op in operations:
            self.assertIsInstance(op, dict)
            assert isinstance(op, dict)
            op_id = op.get("id")
            uri = op.get("uri")
            effects = op.get("effects")
            schema = op.get("inputSchema")

            self.assertIsInstance(op_id, str)
            assert isinstance(op_id, str)
            self.assertNotIn(op_id, seen_ids)
            seen_ids.add(op_id)

            self.assertIsInstance(uri, str)
            assert isinstance(uri, str)
            self.assertTrue(uri.startswith("proc://semcod-algitex/"))
            self.assertTrue(uri.endswith("/v1"))
            self.assertNotIn(uri, seen_uris)
            seen_uris.add(uri)

            self.assertIsInstance(effects, list)
            assert isinstance(effects, list)
            self.assertTrue(effects)
            self.assertTrue(set(effects).issubset(ALLOWED_EFFECTS))

            self.assertIsInstance(schema, dict)
            assert isinstance(schema, dict)
            self.assertEqual(schema.get("type"), "object")
            self.assertIs(schema.get("additionalProperties"), False)

        self.assertEqual(seen_ids, EXPECTED_OPERATION_IDS)

    def test_runtime_refs_resolve_and_invoke_all_six_operations(self) -> None:
        if str(SRC_DIR) not in sys.path:
            sys.path.insert(0, str(SRC_DIR))

        from algitex.todo.classify import TaskTriage

        manifest = _load_manifest()
        operations = manifest["operations"]
        callables: dict[str, Callable[..., Any]] = {
            str(op["id"]): _resolve_runtime_ref(str(op["runtimeRef"]))
            for op in operations
        }
        self.assertEqual(set(callables.keys()), EXPECTED_OPERATION_IDS)

        classify = callables["classify_algitex_message"]
        triage = classify("Remove unused import os")
        self.assertIsInstance(triage, TaskTriage)
        self.assertEqual(triage.category, "unused_import")
        self.assertEqual(triage.tier, "algorithm")
        magic = classify("magic number 404")
        self.assertEqual(magic.category, "magic_known")
        self.assertEqual(magic.number, 404)

        normalise = callables["normalise_algitex_model_name"]
        self.assertEqual(normalise("ollama/qwen3:4b"), "qwen3:4b")
        self.assertEqual(normalise("gpt-4o"), "gpt-4o")

        strip_fences = callables["strip_algitex_code_fences"]
        self.assertEqual(strip_fences("```python\nx = 1\n```"), "x = 1")

        sanitize = callables["sanitize_algitex_constant_name"]
        self.assertEqual(sanitize("MAX_RETRIES", 3), "MAX_RETRIES")
        self.assertEqual(sanitize("bad name", 7), "MAGIC_7")

        validate_py = callables["validate_algitex_python"]
        self.assertTrue(validate_py("x = 1 + 2"))
        self.assertFalse(validate_py("def broken(:"))

        first_int = callables["extract_algitex_first_int"]
        self.assertEqual(first_int("line 42 col 7"), 42)
        self.assertIsNone(first_int("no digits"))

    def test_all_six_output_schemas_are_closed_and_match_live_outputs(self) -> None:
        if str(SRC_DIR) not in sys.path:
            sys.path.insert(0, str(SRC_DIR))

        from dataclasses import asdict

        manifest = _load_manifest()
        by_id = {str(op["id"]): op for op in manifest["operations"]}
        self.assertEqual(set(by_id.keys()), EXPECTED_OPERATION_IDS)
        for op_id, op in by_id.items():
            self.assertIn("outputSchema", op, f"missing outputSchema for {op_id}")
            self.assertIsInstance(op["outputSchema"], dict)

        callables: dict[str, Callable[..., Any]] = {
            op_id: _resolve_runtime_ref(str(op["runtimeRef"]))
            for op_id, op in by_id.items()
        }

        cls_schema = by_id["classify_algitex_message"]["outputSchema"]
        expected_fields = {"category", "tier", "reason", "number"}
        self.assertEqual(cls_schema.get("type"), "object")
        self.assertIs(cls_schema.get("additionalProperties"), False)
        self.assertEqual(set(cls_schema["required"]), expected_fields)
        self.assertEqual(set(cls_schema["properties"]), expected_fields)
        triage_dict = asdict(callables["classify_algitex_message"]("magic number 404"))
        self.assertEqual(set(triage_dict.keys()), expected_fields)
        for key in ("category", "tier", "reason"):
            self.assertIsInstance(triage_dict[key], str)
            self.assertGreaterEqual(len(triage_dict[key]), 1)
        self.assertTrue(triage_dict["number"] is None or isinstance(triage_dict["number"], int))
        tampered = dict(triage_dict)
        tampered["unexpectedField"] = True
        self.assertNotEqual(set(tampered.keys()), set(cls_schema["required"]))

        norm_out = callables["normalise_algitex_model_name"]("ollama/qwen3:4b")
        self.assertIsInstance(norm_out, str)
        self.assertGreaterEqual(len(norm_out), by_id["normalise_algitex_model_name"]["outputSchema"]["minLength"])

        strip_out = callables["strip_algitex_code_fences"]("```python\nx = 1\n```")
        self.assertIsInstance(strip_out, str)
        self.assertEqual(by_id["strip_algitex_code_fences"]["outputSchema"], {"type": "string"})

        san_out = callables["sanitize_algitex_constant_name"]("bad name", 7)
        self.assertIsInstance(san_out, str)
        self.assertGreaterEqual(len(san_out), by_id["sanitize_algitex_constant_name"]["outputSchema"]["minLength"])

        val_out = callables["validate_algitex_python"]("x = 1")
        self.assertIsInstance(val_out, bool)
        self.assertEqual(by_id["validate_algitex_python"]["outputSchema"], {"type": "boolean"})

        int_schema = by_id["extract_algitex_first_int"]["outputSchema"]
        self.assertEqual(set(int_schema["type"]), {"integer", "null"})
        self.assertIsInstance(callables["extract_algitex_first_int"]("line 42"), int)
        self.assertIsNone(callables["extract_algitex_first_int"]("none"))
