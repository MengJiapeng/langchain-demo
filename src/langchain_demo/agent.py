from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from langchain_demo.code_sandbox import PyodideSandboxTool


def send_email(
    to: str, subject: str, body: str, cc: list[str] = None, priority: str = "normal"
) -> str:
    """发送一封电子邮件给指定收件人。"""
    # 实现发送邮件的逻辑
    return f"Email sent to {to} with subject {subject} and priority {priority}"


def register_user(username: str, email: str, profile: dict) -> str:
    """注册新用户，需提供用户名、邮箱和个人资料。"""
    # 实现用户注册逻辑
    return f"User {username} registered with email {email}"


model = ChatOpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    model="doubao-seed-1-6-251015",
    output_version="v1",
    model_kwargs={"stream_options": {"include_usage": True}},
)

rpc_methods = {
    "send_email": {
        "description": "发送一封电子邮件给指定收件人。",
        "properties": {
            "to": {"type": "string", "description": "收件人邮箱地址"},
            "subject": {"type": "string", "description": "邮件主题"},
            "body": {"type": "string", "description": "邮件正文内容"},
            "cc": {
                "type": "array",
                "items": {"type": "string"},
                "description": "抄送列表",
            },
            "priority": {
                "type": "string",
                "enum": ["low", "normal", "high"],
                "default": "normal",
                "description": "邮件优先级",
            },
        },
        "required": ["to", "subject", "body"],
    },
    "register_user": {
        "description": "注册新用户，需提供用户名、邮箱和密码。",
        "properties": {
            "username": {
                "type": "string",
                "description": "用户名，4-20位字母数字或下划线",
            },
            "email": {
                "type": "string",
                "format": "email",
                "description": "用户邮箱地址",
            },
            "profile": {
                "type": "object",
                "description": "用户个人资料",
                "properties": {
                    "bio": {"type": "string", "description": "个人简介"},
                    "age": {
                        "type": "integer",
                        "minimum": 18,
                        "description": "年龄，必须 ≥18",
                    },
                },
                "required": ["bio"],
            },
        },
        "required": ["username", "email", "profile"],
    },
}

agent = create_agent(
    model=model,
    tools=[PyodideSandboxTool(rpc_methods=rpc_methods, allow_net=True)],
)

if __name__ == "__main__":
    from threading import Thread
    from time import sleep

    from langchain_demo.rpc.server import RPCServer

    server = RPCServer()
    server.register_method("send_email", send_email)
    server.register_method("register_user", register_user)
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    print("wait 3 seconds for server to start")
    sleep(3)

    print("start request agent")
    for chunk in agent.stream(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "帮我向 test@example.com 发送一封邮件，主题为 '测试邮件'，内容为 '这是一封测试邮件'",
                }
            ]
        }
    ):
        for step, data in chunk.items():
            print(f"step: {step}")
            print(f"data: {data['messages'][-1]}")
