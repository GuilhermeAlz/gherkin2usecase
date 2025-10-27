from fordllm.utils import TokenFetcher
from openai import OpenAI

class FordLLM():
  def invoke(client, prompt):
    messages = [
    {
        "role": "user",
        "content": prompt
    },
    ]

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=messages,
        top_p = 0.0, # Resposta mais provavel
        n = 1 # Uma unica resposta
    )

    return completion.choices[0].message.content

  def get_client(client_id, client_secret):
    try:
        token_fetcher = TokenFetcher(client_id=client_id, client_secret=client_secret)

        client = OpenAI(
            api_key=token_fetcher.token,
            base_url="https://api.pivpn.core.ford.com/fordllmapi/api/v1"
        )
        
        return client

    except:
        return None