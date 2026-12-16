"""Explore GPT streaming with a comparison table or a single display mode."""

import argparse
import os
import shutil
import textwrap
from itertools import zip_longest

from openai import OpenAI, OpenAIError


def print_row(left, right):
    width = shutil.get_terminal_size().columns
    left_width = min(24, max(14, width // 3))
    right_width = max(1, width - left_width - 3)
    lines = zip_longest(
        textwrap.wrap(left, left_width, drop_whitespace=False),
        textwrap.wrap(right, right_width, drop_whitespace=False),
        fillvalue="",
    )
    for first, second in lines:
        print(f"{first:<{left_width}} | {second}", flush=True)


def display_stream(stream, mode):
    if mode == "table":
        print_row("Incoming delta", "Accumulated response")
        print_row("-" * 14, "-" * 20)

    answer = ""
    for event in stream:
        if event.type in ("response.output_text.delta", "response.refusal.delta"):
            # Each delta contains only the new text.
            answer += event.delta
            if mode == "table":
                print_row(repr(event.delta), answer.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t"))
            elif mode == "delta":
                print(repr(event.delta), flush=True)
            elif mode == "accumulated":
                print(answer, flush=True)
            else:
                print(event.delta, end="", flush=True)
        elif event.type == "error":
            raise SystemExit(event.message)
        elif event.type in ("response.failed", "response.incomplete"):
            raise SystemExit(f"Stream ended early: {event.type}")

    if mode == "table":
        print("\nFull response:")
        print(answer)
    elif mode == "continuous":
        print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=["table", "delta", "accumulated", "continuous"],
        default="table",
        help="Show the comparison table (default) or one live display mode.",
    )
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY before running this script.")

    prompt = input("Prompt: ").strip()
    if not prompt:
        raise SystemExit("Please enter a prompt.")

    client = OpenAI()
    stream = client.responses.create(
        model="gpt-5.4-mini",
        input=prompt,
        stream=True,
    )

    display_stream(stream, args.mode)


if __name__ == "__main__":
    try:
        main()
    except OpenAIError as error:
        raise SystemExit(f"OpenAI request failed: {error}") from None
