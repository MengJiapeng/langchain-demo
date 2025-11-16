from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from langchain_demo.code_sandbox import PyodideSandboxTool


def get_weather(city: str) -> str:
    """Get weather information for a given city.

    Args:
        city: The name of the city to get weather for.

    Returns:
        A string describing the weather for the city.
    """

    return f"It's always sunny in {city}!"


model = ChatOpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    model="doubao-seed-1-6-251015",
    output_version="v1",
    model_kwargs={"stream_options": {"include_usage": True}},
)

agent = create_agent(
    model=model,
    tools=[get_weather, PyodideSandboxTool(allow_net=True)],
)

if __name__ == "__main__":
    for chunk in agent.stream(
        {"messages": [{"role": "user", "content": "What's the weather in Beijing?"}]}
    ):
        for step, data in chunk.items():
            print(f"step: {step}")
            print(f"data: {data['messages'][-1]}")
