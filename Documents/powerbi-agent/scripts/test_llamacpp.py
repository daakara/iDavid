"""
scripts/test_llamacpp.py — Smoke test for the llama-cpp-python provider.

Verifies:
  1. Model loads successfully
  2. Plain JSON generation works (no response_model)
  3. Structured output works (with Pydantic response_model via instructor)
  4. provider_override="llamacpp" routes correctly through llm_json()

Usage:
    python scripts/test_llamacpp.py
"""
import asyncio
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pydantic import BaseModel, Field


class VisualSpec(BaseModel):
    visual_type: str = Field(description="Type of visual, e.g. barChart, card")
    title: str = Field(description="8-12 word takeaway title")
    x: int
    y: int
    width: int
    height: int


class MiniReport(BaseModel):
    report_name: str
    visuals: list[VisualSpec]


async def test_plain_json():
    print("\n[1] Plain JSON generation...")
    from backend.services.llm_service import llamacpp_json
    result = await llamacpp_json(
        prompt='Return a JSON object with keys "status" and "message". status="ok", message="llamacpp works".',
        system="You are a helpful assistant. Always respond with valid JSON only.",
    )
    assert isinstance(result, dict), f"Expected dict, got {type(result)}"
    assert result.get("status") == "ok", f"Unexpected result: {result}"
    print(f"   ✅ {result}")


async def test_structured_output():
    print("\n[2] Structured output via instructor...")
    from backend.services.llm_service import llamacpp_json
    result = await llamacpp_json(
        prompt=(
            "Create a minimal Power BI report spec for a sales KPI dashboard. "
            "Include exactly 2 visuals: one card and one barChart."
        ),
        system="You are a Power BI report designer. Output valid JSON matching the schema.",
        response_model=MiniReport,
    )
    assert isinstance(result, MiniReport), f"Expected MiniReport, got {type(result)}"
    assert len(result.visuals) > 0, "Expected at least 1 visual"
    print(f"   ✅ report_name='{result.report_name}', visuals={len(result.visuals)}")
    for v in result.visuals:
        print(f"      - {v.visual_type}: '{v.title}'")


async def test_llm_json_routing():
    print("\n[3] llm_json() routing with provider_override='llamacpp'...")
    from backend.services.llm_service import llm_json
    result = await llm_json(
        prompt='Return JSON: {"provider": "llamacpp", "working": true}',
        system="Respond only with valid JSON.",
        provider_override="llamacpp",
    )
    assert isinstance(result, dict), f"Expected dict, got {type(result)}"
    print(f"   ✅ {result}")


async def main():
    model_path = "models/qwen2.5-3b-instruct-q4_k_m.gguf"
    if not os.path.exists(model_path):
        print(f"❌ Model not found at '{model_path}'")
        print("   Run: python scripts/download_model.py")
        sys.exit(1)

    print(f"🔥 llama-cpp-python smoke test")
    print(f"   Model: {model_path} ({os.path.getsize(model_path)/1024/1024:.0f} MB)")

    try:
        await test_plain_json()
        await test_structured_output()
        await test_llm_json_routing()
        print("\n✅ All smoke tests passed — llamacpp provider is working.\n")
    except Exception as e:
        print(f"\n❌ Test failed: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
