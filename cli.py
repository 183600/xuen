"""Xuen CLI 入口点。

xuen 通过「从领域词库中纯随机抽取灵感词」＋「由外部 agent 思考」的方式，
模拟人类研究者的迭代研究流程。xuen itself 并不调用任何模型，
仅负责循环组织、状态持久化、TUI 展示与轮次守卫；每一轮的思考内容
由外部 agent（如 opencode、claude、aider）根据提示词完成。

"""

from __future__ import annotations

import argparse
import os
import sys
import yaml

from .ui import configure, ui

def _load_tui():
    """Lazy-import TUI runner; separated for testing the fallback path
    without the ``textual`` package installed."""
    from .tui import run_tui
    return run_tui


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for ``xuen``.

    ``xuen`` implements a research-loop interface: random inspiration words
    are extracted from a domain lexicon each round, and an external agent
    (e.g. opencode, claude, aider) simulates a human researcher's thinking
    to evolve the ``IDEA`` / ``ARTIFACT`` sections.

    Supported modes:
      - TUI (default): graphical terminal interface via ``textual``
      - Console (``--no-tui``): plain terminal output

    Returns:
        An ``ArgumentParser`` instance configured with all supported options.
    """
    p = argparse.ArgumentParser(
        prog="xuen",
        description=(
            "Inspiration-word-driven research loop: generate domain word list → "
            "random word extraction each round → external agent (e.g. opencode) "
            "simulates human researcher thinking to evolve idea/artifact sections"
        ),
        epilog='Example: python main.py "Design a new optimizer"',
    )
    p.add_argument(
        "task",
        nargs="*",
        help="Task description, e.g.: Design a new optimizer",
    )
    p.add_argument(
        "-c", "--config",
        help="Config file path (default: ./config.yaml)",
    )
    p.add_argument(
        "--task-file",
        help="Read task from file (UTF-8, optional BOM supported)",
    )
    p.add_argument(
        "--workspace",
        help="Override workspace directory",
    )
    p.add_argument(
        "--iterations",
        help="Override iteration count (integer or 'inf' for unlimited)",
    )
    p.add_argument(
        "--pick",
        type=int,
        help="Number of random inspiration words per round (>=0, 0=disable)",
    )
    p.add_argument(
        "--regen-words",
        action="store_true",
        help="Ignore existing word list and regenerate",
    )
    p.add_argument(
        "--no-tui",
        action="store_true",
        help="Disable TUI, output directly to terminal",
    )
    p.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output (with --no-tui)",
    )
    # Round-guard CLI options
    p.add_argument(
        "--no-rounds",
        action="store_true",
        help="Disable round guard: each round directly overwrites, no snapshot / best",
    )
    p.add_argument(
        "--rounds-verify",
        choices=("auto", "tests", "user", "ai", "off"),
        help="Candidate verification method (default: auto → run tests if available, "
             "otherwise use fallback scorer)",
    ]
    p.add_argument(
        "--rounds-fallback",
        choices=("user", "ai"),
        help="Fallback scorer when auto mode has no tests available (default: ai)",
    ]
    p.add_argument(
        "--rounds-score",
        type=float,
        metavar="N",
        help="Adoption threshold: candidate promoted to best only if score >= N (0-10, default: 7)",
    )
    return p


def _fail(message: str) -> int:
    """Write a user-visible error to stderr and return the standard argparse error exit code."""
    print(message, file=sys.stderr)
    return 2


def _interrupted() -> int:
    """Standard Ctrl+C exit handling: newline, message, and return exit code 130."""
    print()
    ui.warn("已中断")
    return 130


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass

    try:
        cfg = load_config(args.config)
    except FileNotFoundError as e:
        print(f"找不到配置文件: {e}", file=sys.stderr)
        print("请把 config.example.yaml 复制为 config.yaml（或用 -c 指定）。", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"配置文件解析失败: {e}", file=sys.stderr)
        return 2

    configure(not (args.no_color or not cfg.color))

    if args.workspace is not None:
        workspace = args.workspace.strip()
        if not workspace:
            return _fail("--workspace 不能为空")
        cfg.workspace = workspace
    if args.pick is not None:
        if args.pick < 0:
            return _fail("--pick 必须 >= 0")
        cfg.words.pick = args.pick
    if args.iterations is not None:
        v = args.iterations.strip().lower()
        # 与 config._parse_iterations 保持一致的合法值集合
        if v in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            cfg.loop.iterations = None
        else:
            try:
                cfg.loop.iterations = int(v)
                if cfg.loop.iterations < 1:
                    raise ValueError
        except ValueError:
            return _fail(f"--iterations 无效: {args.iterations!r}"
                         "（应为整数或 inf）")

    # CLI 覆盖发生在 load_config 的校验之后，须对覆盖结果重新校验。
    # --workspace 可绕过 Windows cmd 元字符检查，--iterations 的巨大整数
    # 会让 runner 的 range() 抛 OverflowError（轮次守卫的 CLI 覆盖同理）。
    need_revalidate = args.workspace is not None or args.iterations is not None

    # ---- 轮次守卫 CLI 覆盖 ----
    if args.no_rounds:
        cfg.rounds.enabled = False
    if args.rounds_verify is not None:
        cfg.rounds.verify = args.rounds_verify
        need_revalidate = True
    if args.rounds_fallback is not None:
        cfg.rounds.fallback = args.rounds_fallback
        need_revalidate = True
    if args.rounds_score is not None:
        if not (0.0 <= args.rounds_score <= 10.0):
            return _fail("--rounds-score 必须在 0-10 之间")
        cfg.rounds.adopt_score = args.rounds_score
        need_revalidate = True

    if need_revalidate:
        try:
            _validate(cfg)
        except ValueError as e:
            return _fail(f"参数覆盖无效: {e}")

    try:
        task = _resolve_task(args)
    except KeyboardInterrupt:
        # 交互式询问任务时按 Ctrl+C：与运行期中断同一约定（130），
        # 不能被 _resolve_task 吞成「未提供任务」（退出码 2 + 误导性报错）。
        return _interrupted()
    except SystemExit as e:
        # _resolve_task 已把具体原因打印到 stderr，这里只把退出码转成
        # main() 的返回值：main() 的契约是返回 int（入口 sys.exit(main())），
        # 让 SystemExit 直接外泄会绕过调用方对返回码的处理。
        return e.code if isinstance(e.code, int) else 2
    if not task:
        ui.err("未提供任务")
        return 2

    # TUI 模式（默认）：两个区块面板 + agent 输出日志 + 底部输入框。
    # textual 从 stdin 读取键盘输入：stdin 被重定向/关闭时（如
    # `xuen 任务 < /dev/null` 或先前的管道读到 EOF），TUI 收不到 q 与
    # 输入框内容，循环结束后会一直挂到进程被杀；此时按约定降级为纯终端输出。
    # stdin/stdout 可能为 None（无控制台解释器），getattr 兜底避免启动即 AttributeError。
    tty = all(getattr(stream, "isatty", lambda: False)()
              for stream in (sys.stdin, sys.stdout))
    if cfg.tui and not args.no_tui and tty:
        try:
            run_tui = _load_tui()
        except ImportError:
            ui.warn("未安装 textual，回退到纯终端输出（pip install textual 可启用 TUI）")
        else:
            try:
                return run_tui(cfg, task, regen_words=args.regen_words)
            except KeyboardInterrupt:
                return _interrupted()
            except Exception as e:
                # textual 在应用启动阶段失败时（如终端能力不足）后台线程的
                # 异常兜底尚未接管；在这里统一降级为友好错误与退出码 1。
                ui.err(f"TUI 启动失败: {e}")
                return 1

    from .runner import run  # 延迟导入，加快 --help

    try:
        run(cfg, task, regen_words=args.regen_words)
    except SystemExit as e:
        # SystemExit(None)（如某个库直接 sys.exit()）是正常退出，必须判在
        # isinstance 之前：None 不是 int，否则会被误当日志消息打印出
        # "None" 并返回 2；TUI 路径（tui._run_loop）采用同一约定。
        if e.code is None:
            return 0
        # run() 预检失败（如缺少 agent 命令）会以字符串消息抛 SystemExit；
        # 保持与 main() 其他配置错误一致退出码 2，避免与「全部轮次失败」
        # 的退出码 1 混淆。
        if not isinstance(e.code, int):
            print(e.code, file=sys.stderr)
            return 2
        return e.code
    except KeyboardInterrupt:
        return _interrupted()
    return 0