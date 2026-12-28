"""核对这一讲写到的框架事实：按固定的版本号读官方仓库里的源码（只读文本，不安装、不执行）。
运行：python3 labs-src/agent-frameworks/check_sources.py   （要联网）
数字对不上就报错；对得上就打印 toy.py 里 FACTS 用到的几个数。换版本时改 V，再改 toy.py 的 FACTS。
"""
import json, pathlib, re, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
V = {'langchain': '1.7.1', 'langgraph': '1.3.6', 'llama': '0.14.26', 'openai': '0.30.0', 'claude': '0.2.205'}
LC = f'langchain-ai/langchain/refs/tags/langchain%3D%3D{V["langchain"]}/libs/langchain_v1/langchain'
LG = f'langchain-ai/langgraph/refs/tags/{V["langgraph"]}/libs'
LI = f'run-llama/llama_index/refs/tags/v{V["llama"]}/llama-index-core/llama_index/core'
OA = lambda v: f'openai/openai-agents-python/refs/tags/v{v}/src/agents'
CA = f'anthropics/claude-agent-sdk-python/refs/tags/v{V["claude"]}/src/claude_agent_sdk'
URLS = {
    'lc_factory': f'{LC}/agents/factory.py', 'lc_mw': f'{LC}/agents/middleware/__init__.py', 'lc_todo': f'{LC}/agents/middleware/todo.py',
    'lc_summ': f'{LC}/agents/middleware/summarization.py', 'lc_mcp': f'{LC}/mcp/__init__.py',
    'lg_config': f'{LG}/langgraph/langgraph/_internal/_config.py', 'lg_graph': f'{LG}/langgraph/langgraph/graph/__init__.py', 'lg_types': f'{LG}/langgraph/langgraph/types.py',
    'lg_prebuilt': f'{LG}/prebuilt/langgraph/prebuilt/__init__.py', 'lg_toolnode': f'{LG}/prebuilt/langgraph/prebuilt/tool_node.py', 'lg_react': f'{LG}/prebuilt/langgraph/prebuilt/chat_agent_executor.py',
    'li_agent': f'{LI}/agent/workflow/__init__.py', 'li_base': f'{LI}/agent/workflow/base_agent.py', 'li_memory': f'{LI}/memory/__init__.py', 'li_buffer': f'{LI}/memory/chat_memory_buffer.py', 'li_tools': f'{LI}/tools/__init__.py',
    'oa_init': f'{OA(V["openai"])}/__init__.py', 'oa_config': f'{OA(V["openai"])}/run_config.py', 'oa_tool': f'{OA(V["openai"])}/tool.py', 'oa_deco': f'{OA(V["openai"])}/decorators.py', 'oa_models': f'{OA(V["openai"])}/models/default_models.py',
    'oa_0.22.3': f'{OA("0.22.3")}/tool.py', 'oa_0.23.0': f'{OA("0.23.0")}/tool.py', 'oa_0.24.0': f'{OA("0.24.0")}/tool.py', 'oa_0.25.0': f'{OA("0.25.0")}/tool.py',
    'ca_init': f'{CA}/__init__.py', 'ca_types': f'{CA}/types.py',
}
def get(u):
    with urllib.request.urlopen(urllib.request.Request('https://raw.githubusercontent.com/' + u, headers={'User-Agent': 'curl/8'}), timeout=60) as r: return r.read().decode()
with ThreadPoolExecutor(8) as ex: S = dict(zip(URLS, ex.map(get, URLS.values())))
def need(k, *pats):
    for p in pats:
        assert re.search(p, S[k]), (k, p)

# 默认最多转多少
need('lc_factory', r'"recursion_limit": 9_999', r'graph\.add_node\(\s*"model"', r'graph\.add_node\("tools", tool_node\)')
need('lg_config', r'"LANGGRAPH_DEFAULT_RECURSION_LIMIT", "10007"')
need('oa_config', r'DEFAULT_MAX_TURNS = 10\b', r'"OPENAI_AGENTS_TRACE_INCLUDE_SENSITIVE_DATA", "true"')
need('li_base', r'DEFAULT_MAX_ITERATIONS = 20\b', r'content=str\(e\)')
need('ca_types', r'max_turns: int \| None = None', r'max_budget_usd: float \| None = None', r'fallback_model', r'get_context_usage')
# 工具抛异常时的默认处理
need('lg_toolnode', r'= _default_handle_tool_errors,', r'def _default_handle_tool_errors[\s\S]{0,300}raise e')
need('ca_init', r'except Exception as e:\s+return _tool_error_result\(str\(e\)\)')
err = {}
for k in ('oa_0.22.3', 'oa_0.23.0', 'oa_0.24.0', 'oa_0.25.0', 'oa_tool'):
    err[k] = re.search(r'def default_tool_error_function[\s\S]*?return (f?"[^"]*")', S[k]).group(1)
assert 'str(error)' in err['oa_0.22.3'] and err['oa_0.23.0'] == err['oa_0.24.0'] == '"An error occurred while running the tool. Please try again."'
assert err['oa_0.25.0'] == err['oa_tool'] == '"An error occurred while running the tool."'
# 文章里出现的名字都在
for k, names in {
    'lc_mw': 'SummarizationMiddleware ContextEditingMiddleware HumanInTheLoopMiddleware PIIMiddleware ToolCallLimitMiddleware ModelCallLimitMiddleware ModelFallbackMiddleware ModelRetryMiddleware ToolErrorMiddleware TodoListMiddleware wrap_tool_call before_model wrap_model_call',
    'lc_mcp': 'MCPAdapter LangChainBetaWarning', 'lg_graph': 'END START StateGraph MessagesState', 'lg_prebuilt': 'ToolNode tools_condition create_react_agent', 'lg_types': 'Send Command interrupt',
    'li_agent': 'FunctionAgent ReActAgent CodeActAgent AgentWorkflow', 'li_memory': 'Memory VectorMemoryBlock FactExtractionMemoryBlock', 'li_tools': 'FunctionTool QueryEngineTool',
    'oa_init': 'Agent Runner function_tool MaxTurnsExceeded SQLiteSession OpenAIConversationsSession OpenAIResponsesCompactionSession WebSearchTool FileSearchTool CodeInterpreterTool HostedMCPTool RunState MultiProvider set_tracing_disabled set_trace_processors enable_verbose_stdout_logging trace',
    'ca_init': 'query ClaudeSDKClient ClaudeAgentOptions ResultMessage StreamEvent AgentDefinition create_sdk_mcp_server tool fork_session CanUseTool PreToolUseHookInput'}.items():
    for n in names.split(): need(k, r'\b' + n + r'\b')
need('oa_deco', r'tool = function_tool'); need('lg_react', r'@deprecated\(\s*"create_react_agent has been moved'); need('li_buffer', r'Deprecated')
need('oa_models', r'verbosity="low"')
# 一行 TodoListMiddleware() 往请求里加的两段英文有多长（o200k）；写摘要时默认只看多少
sp = re.search(r'WRITE_TODOS_SYSTEM_PROMPT = """(.*?)"""', S['lc_todo'], re.S).group(1)
td = re.search(r'WRITE_TODOS_TOOL_DESCRIPTION = """(.*?)"""', S['lc_todo'], re.S).group(1)
r = subprocess.run(['node', str(HERE / 'count_tokens.mjs')], input=json.dumps([sp, td]), capture_output=True, text=True, check=True)
trim, keep = (int(re.search(n + r' = (\d+)', S['lc_summ']).group(1)) for n in ('_DEFAULT_TRIM_TOKEN_LIMIT', '_DEFAULT_MESSAGES_TO_KEEP'))
need('lc_summ', r'trigger: \([^=]*\) = None', r'if not self\._trigger_clauses:\s+return False')      # 不设 trigger 就一直不压
facts = {'todo_sys': json.loads(r.stdout)[0], 'todo_tool': json.loads(r.stdout)[1], 'summ_trim': trim, 'summ_keep': keep}
print('官方源码核对通过', V, facts)
exec(re.search(r'^FACTS = .*$', (HERE / 'toy.py').read_text(encoding='utf-8'), re.M).group(0)) if (HERE / 'toy.py').exists() else None
if 'FACTS' in globals(): assert FACTS == facts, ('toy.py 的 FACTS 要改', facts)
