from test import BASE_URL , API_KEY , SYSTEM_PROMPT
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage


from langchain_community.tools import DuckDuckGoSearchResults
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode , tools_condition
from langgraph.checkpoint.memory import MemorySaver

# ========================================
# 1. TOOLS

search = DuckDuckGoSearchResults(max_results=2)
tools = [search]

# ==========================================
# 2. LOCAL LLM - LM STUDIO
# ==========================================
llm=ChatOpenAI(
    model="local-model",
    base_url=BASE_URL,
    api_key=API_KEY,
    temperature=0.2
)
# ===========================================
# 3. BIND TOOLS TO LLM
# ==========================================

llm_with_tools = llm.bind_tools(tools)

# ========================================
# 4. SYSTEM PROMPT
# ========================================

system_prompt=SYSTEM_PROMPT

# ========================================
# 5. AGENT NODE
# ========================================

def agent(state: MessagesState):

    messages=[
        SystemMessage(content=system_prompt),
        *state["messages"]
    ]

    response = llm_with_tools.invoke(messages)

    return{
        "messages": [response]
    }

# ================================
# 6. GRAPH CONSTRUCTION
# ================================

builder = StateGraph(MessagesState)

builder.add_node("agent", agent)

builder.add_node("tools", ToolNode(tools))

builder.add_edge(START,"agent")

builder.add_conditional_edges(
    "agent",
    tools_condition
)

builder.add_edge("tools", "agent")

# ==========================================
# 7. MEMORY / CHECKPOINTING
# ==========================================

memory = MemorySaver()

graph=builder.compile(
    checkpointer=memory
)

# ==========================================
# 8. RUN THE AGENT 
# ==========================================

config = {
    "configurable": {
        "thread_id": "user_001"
    }
}

while True:

    user_input = input("\nYOU: ")

    if user_input.lower() in ["exit", "quit"]:
        break

    response = graph.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": user_input
                }
            ]
        },
        config=config
    )
    print("\nEstrella:", response["messages"][-1].content)