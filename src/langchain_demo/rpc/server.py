import json
import logging
import os
import time
from datetime import datetime

from aiohttp import web


# 配置日志格式
class CustomFormatter(logging.Formatter):
    """自定义日志格式化器"""

    def format(self, record):
        # 添加时间戳
        record.timestamp = datetime.fromtimestamp(time.time()).strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )[:-3]
        return super().format(record)


async def add(params):
    if isinstance(params, list):
        return sum(params)
    elif isinstance(params, dict):
        return params.get("a", 0) + params.get("b", 0)
    else:
        raise ValueError("params must be list or dict")


class RPCServer:
    def __init__(self, host="127.0.0.1", port=8080):
        self.host = host
        self.port = port
        self.methods = {"add": add}
        self.app = None
        self.runner = None
        self.site = None

        # 初始化日志
        self._setup_logging()

    def _setup_logging(self):
        """配置日志"""
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)

        # 确保日志目录存在
        log_dir = "logs"
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 创建文件处理器
        file_handler = logging.FileHandler(os.path.join(log_dir, "rpc_access.log"))
        file_handler.setLevel(logging.INFO)

        # 设置自定义格式
        formatter = CustomFormatter(
            "%(timestamp)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)

        # 添加处理器到logger
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)

    def register_method(self, name, method):
        """注册新的RPC方法"""
        self.methods[name] = method

    def get_methods(self):
        """获取所有已注册的方法"""
        return list(self.methods.keys())

    def _make_response(self, result, req_id):
        return {"jsonrpc": "2.0", "result": result, "id": req_id}

    def _make_error(self, message, req_id, code=-32600):
        return {
            "jsonrpc": "2.0",
            "error": {"code": code, "message": message},
            "id": req_id,
        }

    async def _handle_rpc(self, request):
        start_time = time.time()
        client_ip = request.remote

        # 记录请求开始
        self.logger.info(
            f"REQUEST_START - Client IP: {client_ip} - Path: {request.path}"
        )

        try:
            data = await request.json()
            self.logger.info(f"Incoming request from {client_ip}: {json.dumps(data)}")
        except Exception as e:
            self.logger.error(f"Failed to parse JSON from {client_ip}: {str(e)}")
            return web.json_response(self._make_error("Invalid JSON", None), status=400)

        if not isinstance(data, dict) or "method" not in data:
            self.logger.warning(
                f"Invalid request from {client_ip}: {json.dumps(data) if 'data' in locals() else 'Unknown'}"
            )
            return web.json_response(
                self._make_error(
                    "Invalid Request",
                    data.get("id") if isinstance(data, dict) else None,
                ),
                status=400,
            )

        method_name = data["method"]
        params = data.get("params", [])
        req_id = data.get("id")

        self.logger.info(
            f"Processing method '{method_name}' with params: {json.dumps(params)}"
        )

        if method_name not in self.methods:
            self.logger.warning(f"Method not found from {client_ip}: {method_name}")
            return web.json_response(
                self._make_error(f"Method '{method_name}' not found", req_id)
            )

        try:
            result = await self.methods[method_name](params)
            response_time = time.time() - start_time
            self.logger.info(
                f"REQUEST_END - SUCCESS - Client IP: {client_ip} - Method: {method_name} - Response Time: {response_time:.4f}s - Result: {json.dumps(result)}"
            )
            return web.json_response(self._make_response(result, req_id))
        except Exception as e:
            response_time = time.time() - start_time
            self.logger.error(
                f"REQUEST_END - ERROR - Client IP: {client_ip} - Method: {method_name} - Error: {str(e)} - Response Time: {response_time:.4f}s"
            )
            return web.json_response(self._make_error(str(e), req_id, -32603))

    # 添加中间件以获取真实客户端IP
    @web.middleware
    async def _client_ip_middleware(self, request, handler):
        # 尝试从X-Forwarded-For头获取真实IP
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            request.remote = forwarded_for.split(",")[0].strip()
        else:
            # 尝试从X-Real-IP头获取
            real_ip = request.headers.get("X-Real-IP")
            if real_ip:
                request.remote = real_ip
        return await handler(request)

    async def start(self):
        """启动RPC服务器"""
        self.app = web.Application(middlewares=[self._client_ip_middleware])
        self.app.router.add_post("/rpc", self._handle_rpc)

        self.runner = web.AppRunner(self.app)
        await self.runner.setup()

        self.site = web.TCPSite(self.runner, self.host, self.port)
        await self.site.start()

        self.logger.info(f"RPC Server started at http://{self.host}:{self.port}")

    async def stop(self):
        """停止RPC服务器"""
        if self.site:
            await self.site.stop()
        if self.runner:
            await self.runner.cleanup()

        self.logger.info("RPC Server stopped")

    def run(self):
        """运行RPC服务器（阻塞）"""
        import asyncio

        asyncio.run(self._run())

    async def _run(self):
        """内部运行方法"""
        import asyncio

        await self.start()
        self.logger.info("RPC Server is now running. Press Ctrl+C to stop.")
        try:
            # 使用更优雅的方式保持服务器运行
            # 创建一个future并等待它，这样可以避免不必要的循环和sleep
            shutdown_event = asyncio.Event()
            await shutdown_event.wait()
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal, shutting down...")
        finally:
            await self.stop()


if __name__ == "__main__":
    server = RPCServer()
    server.run()
