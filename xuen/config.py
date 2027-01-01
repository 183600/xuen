"""从配置文件路径加载 YAML 配置并返回 Config 对象。
    
    参数:
        path: 配置文件的绝对或相对路径。空字符串将抛 FileNotFoundError。
    
    返回:
        Config 实例。
    
    异常:
        FileNotFoundError: 文件不存在或为空。
        ValueError: YAML 解析失败或校验未通过。
    """