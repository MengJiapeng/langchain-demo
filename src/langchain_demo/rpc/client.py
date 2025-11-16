import httpx


class JSONRPCClient:
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._id = 0

    async def call(self, method: str, params=None):
        self._id += 1
        payload = {"jsonrpc": "2.0", "method": method, "id": self._id}
        if params is not None:
            payload["params"] = params

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/rpc", json=payload)
            resp.raise_for_status()
            data = resp.json()

            if "error" in data:
                err = data["error"]
                raise RuntimeError(f"JSON-RPC Error [{err['code']}]: {err['message']}")

            return data.get("result")
