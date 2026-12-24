"""进程级运行状态：启动时间与关停标记，供健康检查读取。"""

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class ServiceState:
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_monotonic: float = field(default_factory=time.monotonic)
    shutting_down: bool = False

    @property
    def uptime_seconds(self) -> float:
        return round(time.monotonic() - self.started_monotonic, 3)


state = ServiceState()
