def _prepare_words(cfg: Config, task: str, agent: ShellAgent, words_path: Path,
                    regen_words: bool, sink: Sink) -> List[str]:
    """Prepare the word list for the current round.
    
    Logic priority:
    1. If words.pick=0 → directly skip, don't use inspiration words
    2. If disk word list exists → attempt to load; if damaged only regen_words or 
       reuse=false should abandon, otherwise preserve old library to avoid silent loss
    3. If not regenerated and reuse=true → directly reuse disk library
    4. Otherwise external agent generates new word list in batches, decides whether to save
    5. If generation fails or insufficient, fallback according to config: preserve more 
       complete old library or use temporarily
    
    """
    disk_words: List[str] = []
    if cfg.words.pick > 0:
        try:
            disk_words = words.load_words(words_path)
        except (OSError, UnicodeDecodeError) as e:
            # Word list file damaged (contains invalid encoding) - give clear message 
            # instead of traceback; but --regen-words or reuse=false still regenerate,
            # old library won't be used, won't block the loop
            if not regen_words and cfg.words.reuse:
                raise SystemExit(f"词库读取失败：{e}")
            sink.warn(f"已有词库读取失败（{e}），将重新生成")
            disk_words = []
    
    # If explicitly requested to regenerate, start fresh (empty list); otherwise check disk
    word_list = disk_words if not regen_words else []
    if word_list and cfg.words.reuse:
        sink.ok(f"复用已有词库：{words_path}（{len(word_list)} 个词）")
    elif cfg.words.pick == 0:
        sink.info("words.pick=0：本轮循环不使用灵感词，跳过词库生成")
    else:
        try:
            sink.info(f"通过外部 agent 生成领域词库（目标 {cfg.words.count} 个，"
                      f"每批 {cfg.words.batch} 个）")
            word_list = words.generate_words_shell(
                agent, task, cfg.words.count, cfg.words.batch,
                info=sink.info, warn=sink.warn, stop=sink.should_stop,
            )
            # If generated result is empty, don't save to disk: avoid overwriting usable disk library with empty list
            # If generated list is incomplete, don't save either: otherwise next reuse will use incomplete list
            if word_list and len(word_list) < cfg.words.count and disk_words and len(word_list) < len(disk_words):
                if cfg.words.reuse and not regen_words:
                    sink.warn(f"词库生成未完成（{len(word_list)} 个），"
                              f"保留并复用磁盘上更完整的旧词库"
                              f"（{len(disk_words)} 个词）")
                    word_list = disk_words
                else:
                    # words.reuse=false and --regen-words explicitly reject reusing old library,
                    # but also can't overwrite with incomplete list; use temporary result
                    sink.warn(
                        f"词库生成未完成（{len(word_list)}/{cfg.words.count}），"
                        "本次临时使用，不覆盖磁盘上更完整的旧词库")
            elif word_list:
                words.save_words(words_path, word_list)
                sink.ok(f"词库已保存：{words_path}（{len(word_list)} 个词）")
            elif disk_words and not regen_words and cfg.words.reuse:
                # Generation failed but usable library exists on disk: fallback to reuse, not abort
                # words.reuse=false explicitly disables reuse, can't bypass old library
                word_list = disk_words
                sink.warn(f"词库生成失败，回退复用已有词库"
                          f"（{len(disk_words)} 个词）")
            elif disk_words and regen_words:
                # --regen-words explicitly ignores existing library: generation failure shouldn't silently
                # fall back to old library (user may need new words because old library is unusable); 
                # keep empty library, explicit failure message below
                sink.warn("词库生成失败；--regen-words 已按请求忽略磁盘上的"
                          f"旧词库（{len(disk_words)} 个词）")
        except (OSError, ValueError) as e:
            # ValueError: prompt contains NUL bytes when Popen throws embedded null byte
            # (e.g. --task-file reads binary file); treat same as startup failure
            raise SystemExit(f"词库生成失败：{e}")
        
        # Empty word list doesn't mean "continue anyway"; if empty and words.pick>0 with no stop requested,
        # raise explicit failure to halt the loop
    if not word_list and cfg.words.pick > 0 and not sink.should_stop():
        raise SystemExit(f"词库为空，无法继续。文件：{words_path}")
    return word_list