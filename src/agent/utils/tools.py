from typing import Annotated
from langchain_core.messages.tool import tool_call
from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import ToolMessage
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from langchain_core.runnables import RunnableConfig
from src.agent.utils.state import State
import pandas as pd
import os
from dotenv import load_dotenv
import ast
import csv
import operator

load_dotenv()

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        op = _OPERATORS[type(node.op)]
        return op(left, right)
    if isinstance(node, ast.UnaryOp):
        operand = _eval_node(node.operand)
        op = _OPERATORS[type(node.op)]
        return op(operand)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
    raise ValueError(f"Unsupported expression: {ast.dump(node)}")

@tool
def calculator(expression: str) -> str:
    """
    Evaluate basic operations
    """
    try:
        # Parse the expression into an AST
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree)
        return str(result)
    except Exception as e:
        return f"Error on evaluating expression: {e}"

@tool
def get_available_debts(
    config: RunnableConfig, tool_call_id: Annotated[str, InjectedToolCallId]
) -> dict:
    user_id = config.get("configurable").get("customer_id")

    csv_path = os.path.join(os.path.dirname(__file__), "dummy-data", "dummy-debts.csv")
    debts = []

    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row.get("customer_id") == user_id:
                debts.append(row)

    return Command(
        update={
            "customer_debts": debts,
            "messages": [
                ToolMessage("Debts successfully retrieved.", tool_call_id=tool_call_id)
            ],
        }
    )

@tool
def get_available_offers(
    tool_call_id: Annotated[str, InjectedToolCallId],
    debt_ids: list[str],
    config: RunnableConfig,
) -> dict:
    customer_id = config.get("configurable").get("customer_id")
    csv_path = os.path.join(os.path.dirname(__file__), "dummy-data", "dummy-offers.csv")

    offers_for_requested_ids = {debt_id: [] for debt_id in debt_ids}

    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            row_customer_id = row.get("customer_id")
            row_debt_id = row.get("debt_id")

            if (row_customer_id == customer_id and
                row_debt_id in offers_for_requested_ids):
                offers_for_requested_ids[row_debt_id].append(row)

    offers_for_requested_ids = {k: v for k, v in offers_for_requested_ids.items() if v}

    return Command(
        update={
            "available_offers": offers_for_requested_ids,
            "messages": [
                ToolMessage("Offers successfully retrieved.", tool_call_id=tool_call_id)
            ]
        }
    )

@tool
def filter_offers(
    debt_id: str, queries: list[str], state: Annotated[State, InjectedState]
) -> dict:
    offers = state.get("available_offers", {}).get(debt_id)

    if not offers:
        return {"filtered_offers": []}

    df = pd.DataFrame(offers)
    df = df.astype(
        {"offer_id": "string",
         "debt_id": "string",
         "customer_id": "string",
         "num_installments": "int",
         "installment_value": "float",
         "downpayment": "float",
         "outstanding_balance": "float",
         "type": "string"
        }
    )

    if "due_date" in df.columns:
        df["due_date"] = pd.to_datetime(df["due_date"]).dt.date

    for query in queries:
       try:
        df = df.query(query)
       except Exception as e:
        continue # Ignore invalid queries
    
    filtered_offers = df.to_dict(orient="records")
    return {"filtered_offers": filtered_offers}

@tool
def double_check_offer(
    offer_dict: dict,
    state: Annotated[State, InjectedState]
) -> dict:
    debt_id = offer_dict.get("debt_id")
    valid_offers = state.get("available_offers", {}).get(debt_id, [])

    offer_df = pd.DataFrame([offer_dict]).astype(
        {"offer_id": "string",
         "debt_id": "string",
         "customer_id": "string",
         "num_installments": "int",
         "installment_value": "float",
         "downpayment": "float",
         "outstanding_balance": "float",
         "type": "string"
        }
    )

    is_valid = False
    for valid_offer in valid_offers:
        valid_offer_df = pd.DataFrame([valid_offer]).astype(
            {"offer_id": "string",
             "debt_id": "string",
             "customer_id": "string",
             "num_installments": "int",
             "installment_value": "float",
             "downpayment": "float",
             "outstanding_balance": "float",
             "type": "string"
        })

        if offer_df.equals(valid_offer_df):
            is_valid = True
            break

    return {"is_valid": is_valid}

tools = [
    calculator,
    get_available_debts,
    get_available_offers,
    filter_offers,
    double_check_offer
]