from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

# Corrected relative imports for the utils sub-package
from src. agent.utils.state import State, ConfigSchema, InputState, OutputState
from src.agent.utils.nodes import (
first_input_validation_layer,
input_validation_agent,
output_validation_agent, agent)
from src.agent.utils.tools import tools

# — Environment Setup --
load_dotenv()

# —- Graph Setup ---
# Memory for checkpointing
memory = MemorySaver()

# StateGraph Initialization
graph_builder = StateGraph(
State, config_schema=ConfigSchema, input=InputState, output=OutputState
)

# Add Nodes; agent and tools
graph_builder.add_node("input_validation", first_input_validation_layer) 
graph_builder.add_node("input_validation_agent", input_validation_agent)
graph_builder.add_node("reneg_agent", agent)
graph_builder.add_node("output_val_agent", output_validation_agent)
graph_builder.add_node("tools", ToolNode(tools))


def route_tools_output(state: State):
    if isinstance(state, list):
        ai_message = state [-1]
    elif messages := state.get("messages", []):
        ai_message = messages [-1]
    else:
        raise ValueError(f"No messages found in input state to tool_edge: {state}")
        
    if hasattr(ai_message, "tool_calls") and len(ai_message.tool_calls) > 0:
        return "output_val_agent"

# Define Edges: entry point and conditional routing
graph_builder.add_edge(START, "input_validation")
graph_builder.add_conditional_edges(
    "input_validation",
    lambda state: state.get("input_1st_val_layer", {}).get("warning_fag", False),
    {
        True: END,
        False: "input_validation_agent"
    },
)

graph_builder.add_conditional_edges(
    "input_validation_agent",
    lambda state: state.get("input_1st_val_layer", {}).get("warning_fag", False),
    {
        True: END,
        False: "reneg_agent"
    },
)

graph_builder.add_conditional_edges(
    "reneg_agent",
    route_tools_output,
    {
        "tools": "tools",
        "output_val_agent": "output_val_agent"
    },
)

graph_builder.add_edge("tools", "reneg_agent")

graph_builder.add_conditional_edges(
    "output_validation_agent",
    lambda state: state.get("output_validation_layer", {}).get("approve_message", True),
    {
        False: "reneg_agent",
        True: END
    },
)

graph = graph_builder.compile()

config = {
    "configurable": {
        "thread_id": "2",
        "customer_id": "",
    }
}

if __name__ == "__main__":
    print("Starting financial assistant chat. Type 'quit' to exit.")
while True:
    try:
        user_input = input("User: ")
        if user_input.lower() in ["quit", "exit", "g"]:
            print ("Goodbye!")
            break
        if not user_input.strip():
            continue
        
        result = graph. invoke(
            {"messages": [{"role": "user", "content": user_inputl}]}, config
        )
        
        if result and "messages" in result and result["messages"]:
            print("Assistant:", result["messages"][-1].content)
        else:
            print("Assistant: I received an empty response.")

    except KeyboardInterrupt:
        print ("\Goodbye!")
        break
    except Exception as e:
        print(f"An error occured {e}")
        pass