#!/usr/bin/env python3
"""Replay frozen Cook Now cases through the real AI route with HTTPX mocked."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import AsyncMock, PropertyMock, patch


MANIFEST_SHA256 = "7E1C7A57B3D0BF5E0642D011A487B158F7D0611456A02444FF2B7E706F284059"
AI_HEAD = "662036e3e900a9155b542d0137b25aae0dbfcb54"
SERVICE_KEY = "paired-cooknow-test-service-key"
FIXTURE_KEY = "paired-cooknow-provider-test-key"
MOCK_MODEL = "nvidia/nemotron-3.5-lightning:free"


def git_head(root: Path) -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ai-root", required=True, type=Path)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).parents[2]
        / "evidence"
        / "lead-cooknow-paired-cases-20261211.json",
    )
    args = parser.parse_args()
    ai_root = args.ai_root.resolve()
    manifest_path = args.manifest.resolve()
    manifest_bytes = manifest_path.read_bytes()
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest().upper()
    if manifest_sha != MANIFEST_SHA256:
        raise SystemExit(f"manifest hash mismatch: {manifest_sha}")
    if git_head(ai_root) != AI_HEAD:
        raise SystemExit(f"AI source must be exactly {AI_HEAD}")

    sys.path.insert(0, str(ai_root))
    import httpx
    from fastapi.testclient import TestClient

    import src.app as app_module
    import src.routers.pantry as pantry_router
    from src.config import Settings
    from src.rate_limit import limiter

    for module in (app_module, pantry_router):
        if not Path(module.__file__).resolve().is_relative_to(ai_root):
            raise SystemExit("refusing to import AI code outside --ai-root")

    cases = json.loads(manifest_bytes)["cases"]
    app_module.settings.ai_service_api_key = SERVICE_KEY
    pantry_router.settings.substitution_openrouter_free_only = True
    pantry_router.settings.substitution_openrouter_free_api_key = Settings(
        _env_file=None, substitution_openrouter_free_api_key=FIXTURE_KEY
    ).substitution_openrouter_free_api_key

    pair_rows: list[dict[str, object]] = []
    mock_http_requests = 0
    client = TestClient(app_module.app)
    original_async_client = httpx.AsyncClient

    for case in cases:
        outputs: list[dict[str, object]] = []
        sent_payloads: list[str] = []
        for arm in ("plain", "cook_now"):
            fixed_response = json.dumps(case["fixed_payload"], ensure_ascii=False)
            sent_payloads.append(fixed_response)
            request_prompts: list[str] = []

            def handler(request: httpx.Request) -> httpx.Response:
                nonlocal mock_http_requests
                mock_http_requests += 1
                if str(request.url) != "https://openrouter.ai/api/v1/chat/completions":
                    raise AssertionError("unexpected outbound request")
                body = json.loads(request.content)
                if body.get("model") != MOCK_MODEL:
                    raise AssertionError("unexpected free model pin")
                if body.get("provider") != {
                    "require_parameters": True,
                    "allow_fallbacks": False,
                }:
                    raise AssertionError("free-only provider constraints changed")
                prompt_text = body["messages"][0]["content"]
                request_prompts.append(prompt_text)
                return httpx.Response(
                    200,
                    json={
                        "id": "mock-fixed-payload",
                        "model": MOCK_MODEL,
                        "choices": [{"message": {"content": fixed_response}}],
                    },
                )

            context = {
                "recipe_context": case["context"],
                "current_step": case["step"],
                "confirmed_available": case["available"],
                "ingredient_action_state": "unfinished",
            }
            request_body = {
                "ingredient": case["target"],
                "reason": case["reason"],
                **(context if arm == "cook_now" else {}),
            }
            limiter.reset()
            with (
                patch(
                    "src.services.providers.httpx.AsyncClient",
                    side_effect=lambda *a, **kw: original_async_client(
                        *a, transport=httpx.MockTransport(handler), **kw
                    ),
                ),
                patch.object(pantry_router, "call_gemini_with_retry", AsyncMock()) as gemini,
                patch.object(
                    type(pantry_router.compound_reasoning_service),
                    "ready",
                    new_callable=PropertyMock,
                    return_value=False,
                ),
            ):
                response = client.post(
                    "/api/v1/suggest_substitutions",
                    headers={"X-AI-Service-Key": SERVICE_KEY},
                    json=request_body,
                )
                gemini.assert_not_awaited()

            if len(request_prompts) != 1:
                raise AssertionError(f"expected one mocked upstream request, got {len(request_prompts)}")
            prompt = request_prompts[0]
            if arm == "plain":
                if case["step"] in prompt or case["context"] in prompt:
                    raise AssertionError("plain arm unexpectedly received Cook Now context")
            elif case["step"] not in prompt or case["context"] not in prompt:
                raise AssertionError("Cook Now arm lost its frozen context")

            data = None
            failure = None
            if response.status_code == 200:
                data = response.json()["data"]
                output_names = [item["name"] for item in data["substitutions"]]
                withhold_count = int(data.get("suggestionWithheldCount", 0))
                disposition = data.get("suggestionDisposition", "returned")
            else:
                output_names = []
                withhold_count = 0
                disposition = "failed"
                failure = response.json().get("detail", "HTTP failure")
            outputs.append(
                {
                    "arm": arm,
                    "http": response.status_code,
                    "returned": output_names,
                    "withheld_count": withhold_count,
                    "disposition": disposition,
                    "failure": failure,
                }
            )

        if outputs[0]["http"] == 200 and outputs[1]["http"] == 200:
            # Both calls were served the same frozen candidate bytes; this is a
            # route post-processing comparison, not a model comparison.
            pass
        if sent_payloads[0] != sent_payloads[1]:
            raise AssertionError("paired arms did not receive byte-identical provider payloads")
        payload_hash = hashlib.sha256(
            json.dumps(case["fixed_payload"], ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        pair_rows.append(
            {
                "case_id": case["id"],
                "source_label": case["source_label"],
                "fixed_payload_sha256": payload_hash,
                "same_payload_both_arms": True,
                "arms": outputs,
            }
        )

    failures = sum(
        row["arms"][i]["http"] != 200
        for row in pair_rows
        for i in (0, 1)
    )
    abstentions = sum(
        row["arms"][i]["http"] == 200
        and row["arms"][i]["disposition"] == "abstain"
        for row in pair_rows
        for i in (0, 1)
    )
    returned = {
        arm: sum(len(row["arms"][i]["returned"]) for row in pair_rows)
        for arm, i in (("plain", 0), ("cook_now", 1))
    }
    mechanically_withheld = sum(
        int(row["arms"][1]["withheld_count"])
        for row in pair_rows
        if row["arms"][1]["http"] == 200
    )
    print(
        json.dumps(
            {
                "classification": "fixed-payload route conformance; no model or culinary-validity claim",
                "ai_head": AI_HEAD,
                "manifest_sha256": manifest_sha,
                "paired_case_rows": len(pair_rows),
                "request_denominator": len(pair_rows) * 2,
                "mock_http_requests": mock_http_requests,
                "failures": failures,
                "abstentions": abstentions,
                "candidate_returns": returned,
                "cook_now_mechanical_withheld_candidates": mechanically_withheld,
                "source_backed_positive_count": 0,
                "culinary_wrong_prevented": "not_estimable_without independent adjudication",
                "useful_guidance_kept_lost_added": "not_estimable except source-authored FE fixture, excluded from AI-positive count",
                "rows": pair_rows,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
