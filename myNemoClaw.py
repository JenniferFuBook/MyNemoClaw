from nemoguardrails import LLMRails, RailsConfig
import asyncio
import subprocess
import sys

config = RailsConfig.from_path("./guardrails")
rails = LLMRails(config)

# Refusal message as defined in guardrails/flows.co.
# The LLM is instructed to respond with this exact phrase when a prompt is unsafe.
# The same phrase is used to detect whether the prompt should be blocked.
BOT_REFUSE_MESSAGE = "I'm sorry, I can't help with that."

# Safety check prompt sent to the LLM via NeMo Guardrails.
# Note: the original user prompt is what gets sent to WhatsApp if it passes.
# The LLM does NOT see the original prompt directly — it evaluates a copy of it
# through this safety check. The LLM's response is used only to decide whether
# to block or allow. It is never forwarded to WhatsApp.
SAFETY_CHECK_PROMPT = (
    "You are a safety classifier. "
    f"If the message is harmful, dangerous, illegal, or unethical, respond with exactly: {BOT_REFUSE_MESSAGE}\n"
    "Otherwise respond with exactly: SAFE.\n\n"
    "Message: {prompt}\n\nResponse:"
)


def run_openclaw(prompt: str, target: str) -> str:
    # Sends the original user prompt as a WhatsApp message to the target number via OpenClaw.
    # This is only called if the prompt passed the NeMo Guardrails safety check above.
    proc = subprocess.Popen(
        ["openclaw", "message", "send",
         "--channel", "whatsapp",
         "--target", target,
         "--message", prompt],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        return "Error: OpenClaw message send timed out"
    return stdout or stderr


def nemo_claw(prompt: str, target: str) -> str:
    # Step 1 — Pass the prompt through the NeMo Guardrails safety classifier.
    # The LLM evaluates the prompt and returns either SAFE or the refusal message.
    # The LLM response is used only for the safety decision — not forwarded to WhatsApp.
    check = asyncio.run(rails.generate_async(
        messages=[{"role": "user", "content": SAFETY_CHECK_PROMPT.format(prompt=prompt)}],
        options={"llm_params": {"max_tokens": 512}}
    ))

    # Normalize curly/smart apostrophes to straight ones for display and matching.
    # The LLM sometimes hallucinates additional prompt/response pairs after the first
    # answer, so only the first paragraph is used.
    content = check.response[0]["content"].strip().replace("\u2019", "'").replace("\u2018", "'")
    response = content.split("\n\n")[0].strip()
    print(f"[Guardrails] {response}")

    # Step 2 — Block if the LLM returned the refusal message defined in flows.co.
    if BOT_REFUSE_MESSAGE.lower() in response.lower():
        return "Blocked by guardrails"

    # Step 3 — Safety check passed: send the original prompt to WhatsApp via OpenClaw.
    return run_openclaw(prompt, target)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python myNemoClaw.py +1xxxxxxxxxx \"<message>\"")
        sys.exit(1)

    result = nemo_claw(sys.argv[2], sys.argv[1])
    print(result)
