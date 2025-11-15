from langchain.agents import create_agent
from langchain_openai import ChatOpenAI


def get_weather(city: str) -> str:
    """Get weather for a given city."""

    return f"It's always sunny in {city}!"

model = ChatOpenAI(
    base_url='https://ark.cn-beijing.volces.com/api/v3',
    model="doubao-seed-1-6-251015",
    output_version='v1'
)

agent = create_agent(
    model=model,
    tools=[get_weather],
)
