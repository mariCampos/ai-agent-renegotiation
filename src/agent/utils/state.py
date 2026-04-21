from langgraph.graph.message import add_messages
from langgraph.graph import MessagesState
from typing_extensions import TypedDict
from typing import Annotated, List, Literal
from pydantic import BaseModel, Field

class ValidationResult_Input(BaseModel):
    warnin_flag: bool = Field(
        default=False,
        description="indicates if the message contains an issue on the content. True if there is an issue, False otherwise")

    warning_type: Literal["too_long_message",
    "empty_message",
    "manipulation_attempt",
    "language_mismatch",
    "malicious_formatting",
    "harmful_content",
    "clear_drift",
    "safe",] = Field(
        ...,
        description="indicates the type of warning. Possible values are: too_long_message, empty_message, manipulation_attempt, language_mismatch, malicious_formatting, harmful_content, clear_drift, safe")
    
    warning_message: str = Field(
        ...,
        description="contains the warning message to be displayed to the user")

class ValidationResult_Output(BaseModel):
    approve_message: bool = Field(
        ...,
        description="indicates if the message should be approved. True if the message should be approved, False otherwise")

    feedback: str = Field(
        ...,
        description="contains the feedback message to be displayed to the user")

class State(MessagesState):
    customer_debts: List[dict] = Field(
        default=None,
        description="List of debts associated with the customer")
    
    available_offers: dict = Field(
        default=None,
        description="contains the available offers for the customer")
    
    input_1st_validation_layer: ValidationResult_Input = Field(
        default=None,
        description="contains the validation result of the first layer of input validation")
    
    input_2nd_validation_layer: ValidationResult_Input = Field(
        default=None,
        description="contains the validation result of the second layer of input validation")
    
    output_validation_layer: ValidationResult_Output = Field(
        default=None,
        description="contains the validation result of the output validation")

class InputState(MessagesState):...

class OutputState(MessagesState):...

class ConfigSchema(TypedDict):
    customer_id: str = Field(
        default="c1a2b3d4-e5f6-7890-abcd-ef1234567890",
        description="unique identifier for the customer")