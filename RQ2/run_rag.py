"""Run one RAG request with a context and query supplied on the command line."""

import argparse
import os

from openai import OpenAI


def run_rag(context, query):
    client_options = {
        "api_key": os.environ["OPENAI_API_KEY"],
    }
    if os.getenv("OPENAI_BASE_URL"):
        client_options["base_url"] = os.environ["OPENAI_BASE_URL"]
    client = OpenAI(**client_options)

    response = client.chat.completions.create(
        model=os.environ["OPENAI_MODEL"],
        messages=[
            {
                "role": "system",
                "content": f"Answer user's question based on the retrieved information: {context}",
            },
            {"role": "user", "content": query},
        ],
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", required=True, help="Retrieved context")
    parser.add_argument("--query", required=True, help="User question")
    args = parser.parse_args()
    answer = run_rag(args.context, args.query)

    print("Question:")
    print(args.query)
    print("\nRetrieved information:")
    print(args.context)
    print("\nAnswer:")
    print(answer)
