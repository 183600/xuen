has_placeholder, _ = _has_valid_placeholder(command)
    if not has_placeholder:
        if re.search(r'\$\$(?:prompt_file|prompt)(?![A-Za-z0-9_])', command):
            raise ValueError("agent.command: 必须包含会被实际替换")
        if command.endswith('$$prompt'):
            raise ValueError("agent.command: 必须包含会被实际替换")
        raise ValueError("agent.command: 必须包含会被实际替换")