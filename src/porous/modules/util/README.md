# Jobs and results · 作业和结果管理

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

A separate worker runs approved jobs. After failure, inspect stored status and results before resubmitting.

## 中文

准备和提交由 `comm.py` 管理，已确认的任务交给独立进程执行。遇到失败时先查作业状态与已有结果，避免重复提交。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`comm.py`](comm.py) | Manage preparation, confirmation tokens, cancellation and idempotent job submission. |
| [`worker.py`](worker.py) | Execute the local engine in a separate process, track timeouts and collect step results. |
| [`store.py`](store.py) | Persist and retrieve structures, calculations and properties through resources and paginated lists. |
| [`summary.py`](summary.py) | Render structured results with units, uncertainty, loading basis and error guidance. |
| [`common.py`](common.py) | Share JSON validation, size limits, identifiers, hashes and timestamps. |
| [`validation.py`](validation.py) | Exercise job transitions in an isolated counter without running a simulation. |
| [`__init__.py`](__init__.py) | Mark the shared utility package without starting background jobs on import. |
