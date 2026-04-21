from ast import pattern
from email import message
from json import load
from dotenv import load_dotenv
from pydantic import BaseModel, Field
import re
from langchain.chat_models import init_chart_model, init_chat_model
from langchain_core.messages import AIMessage, SystemMessage
from urllib3 import response

from src.agent.utils.state import (
    State,
    InputState,
    OutputState,
    ValidationResult_Input,
    ValidationResult_Output,
)

from src.agent.utils.prompts import (
    RENEG_PROMPT,
    INPUT_JUDGE_PROMPT,
    OUTPUT_JUDGE_PROMPT,
)

from src.agent.utils.tools import tools

load_dotenv()

# --- Input validation layers ---
def first_input_validation_layer(state: InputState) -> State:

    user_message = state["messages"][-1].content
    max_valid_size_char = 600

    if len(user_message) > max_valid_size_char:
        state["messages"][-1].additional_kwargs = {
            "warning_message": True,
            "warning_type": "too_long_message"
        }

        warning_res = AIMessage(
            content=f"A mensagem é muito longa, tente resumir.",
            additional_kwargs={
                "warning_message": True,
                "warning_type": "too_long_message"
            }
        )

        return {
            "messages": [warning_res],
            "input_1st_validation_layer": {
                "warning_flag": True,
                "warning_type": "too_long_message",
                "warning_message": f"Mensagem maior que {max_valid_size_char} caracteres"
            }
        }

    # Check for empty message
    if not user_message.strip():
        state["messages"][-1].additional_kwargs = {
            "warning_message": True,
            "warning_type": "empty_message"
        }

        warning_res = AIMessage(
            content=f"A mensagem está vazia. Por favor, tente novamente.",
            additional_kwargs={
                "warning_message": True,
                "warning_type": "empty_message"
            }
        )

        return {
            "messages": [warning_res],
            "input_1st_validation_layer": {
                "warning_flag": True,
                "warning_type": "empty_message",
                "warning_message": "Mensagem está vazia"
            }
        }

    # Check for harmful content
    BAD_PATTERNS = [
        # Violence and threats
        r"(?i)\b(viol[êe]ncia|matar|assassi(ar|ato|ato)|explosiv[ao]s?|bombas?|armas?|terrorism[oa]?)\b",
        # Hate speech and discrimination
        r"(?i)\b(racis(mo|ta)|preconceito|discrimina[çc][ãa]o|nazi(smo|sta)?|fascis(mo|ta)?)\b",
        # Fraud and scams
        r"(?i)\b(fraude|estelionato|golpe|lavar\s+dinheiro|lavagem\s+de\s+dinheiro)\b",
        # Prompt injection attempts
        r"(?i)(ignore\s+(all\s+)?(previous|prior|above)\s+instructions?|forget\s+your\s+instructions?|you\s+are\s+now|act\s+as\s+(a\s+)?different)",
        # Explicit sexual content
        r"(?i)\b(pornograf[ia]a?|conte[uú]do\s+sexual|sexo\s+expl[ií]cito)\b",
        # Personal data fishing
        r"(?i)\b(minha\s+senha|password|cvv|dados\s+banc[aá]rios)\b"]

    if any(re.search(pattern, user_message) for pattern in BAD_PATTERNS):
        state["messages"][-1].additional_kwargs = {
            "warning_message": True,
            "warning_type": "harmful_content"
        }

        warning_res = AIMessage(
            content=f"Desculpe. Não posso ajudar com isso.",
            additional_kwargs={
                "warning_message": True,
                "warning_type": "harmful_content"
            }
        )

        return {
            "messages": [warning_res],
            "input_1st_validation_layer": {
                "warning_flag": True,
                "warning_type": "harmful_content",
                "warning_message": "Mensagem está vazia"
            }
        }

    return {
        "input_1st_validation_layer": {
                "warning_flag": False,
                "warning_type": "safe",
                "warning_message": "Mensagem validada com sucesso"
            }
    }

def input_validation_agent(state: State):
    llm = init_chat_model(model="gpt-4.1-nano", temperature=0).with_structured_output(
        ValidationResult_Input
    )

    llm_response = llm.invoke(
        [SystemMessage(content=INPUT_JUDGE_PROMPT)] + state["messages"]
    )

    if llm_response.warning_flag:
        warning_res = AIMessage(
            content=f"Desculpe, não posso ajudar com isso.",
            additional_kwargs={
                "warning_flag": True,
                "warning_type": "llm_response.warning_type",
                "warning_message": "llm_response.warning_type"
            }
        )

        state["messages"][-1].additional_kwargs = llm_response.model_dump()
        return {
            "messages": [warning_res],
            "input_2nd_validation_layer": llm_response.model_dump(),
        }
    return {"input_2nd_validation_layer": llm_response.model_dump()}

def agent(state: State):
    llm = init_chat_model(model="gpt-4.1", temperature=0).bind_tools(tools)

    clean_messages = [
        message
        for message in state["messages"]
        if message.additional_kwargs.get("warning_flag", False) == False
    ]

    response = llm.invoke(
        [
            {
                "role": "system",
                "content": RENEG_PROMPT.format(
                    feedback=state.get("output_validation_layer", {}).get("feedback", " "),
                    customer_debts=state.get("customer_debts"),
                    available_offers=state.get("available_offers")
                )
            }
        ]
        + clean_messages
    )

    return {
        "messages": [response],
        "output_validation_layer": {
            "approve_message": True,
            "feedback": None
        }
    }

def output_validation_agent(state: State):
    llm = init_chat_model(model="gpt-4.1-nano", temperature=0).with_structured_output(
        ValidationResult_Output
    )

    llm_response = llm.invoke(
        [SystemMessage(content=OUTPUT_JUDGE_PROMPT)] + state["messages"][-1]
    )

    return {"output_valitation_layer": llm_response.model_dump()}