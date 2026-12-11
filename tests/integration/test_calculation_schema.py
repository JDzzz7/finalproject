import pytest
from pydantic import ValidationError
from uuid import uuid4
from datetime import datetime
from app.schemas.calculation import (
    CalculationCreate,
    CalculationUpdate,
    CalculationResponse
)

def test_calculation_create_valid():
    """Test creating a valid CalculationCreate schema."""
    data = {
        "type": "addition",
        "inputs": [10.5, 3.0],
        "user_id": uuid4()
    }
    calc = CalculationCreate(**data)
    assert calc.type == "addition"
    assert calc.inputs == [10.5, 3.0]
    assert calc.user_id is not None

def test_calculation_create_missing_type():
    """Test CalculationCreate fails if 'type' is missing."""
    data = {
        "inputs": [10.5, 3.0],
        "user_id": uuid4()
    }
    with pytest.raises(ValidationError) as exc_info:
        CalculationCreate(**data)
    # Look for a substring that indicates a missing required field.
    assert "required" in str(exc_info.value).lower()

def test_calculation_create_missing_inputs():
    """Test CalculationCreate fails if 'inputs' is missing."""
    data = {
        "type": "multiplication",
        "user_id": uuid4()
    }
    with pytest.raises(ValidationError) as exc_info:
        CalculationCreate(**data)
    assert "required" in str(exc_info.value).lower()

def test_calculation_create_invalid_inputs():
    """Test CalculationCreate fails if 'inputs' is not a list of floats."""
    data = {
        "type": "division",
        "inputs": "not-a-list",
        "user_id": uuid4()
    }
    with pytest.raises(ValidationError) as exc_info:
        CalculationCreate(**data)
    error_message = str(exc_info.value)
    # Ensure that our custom error message is present (case-insensitive)
    assert "input should be a valid list" in error_message.lower(), error_message

def test_calculation_create_unsupported_type():
    """Test CalculationCreate fails if an unsupported calculation type is provided."""
    data = {
        "type": "square_root",  # Unsupported type
        "inputs": [25],
        "user_id": uuid4()
    }
    with pytest.raises(ValidationError) as exc_info:
        CalculationCreate(**data)
    error_message = str(exc_info.value).lower()
    # Check that the error message indicates the value is not permitted.
    assert "one of" in error_message or "not a valid" in error_message

def test_calculation_update_valid():
    """Test a valid partial update with CalculationUpdate."""
    data = {
        "inputs": [42.0, 7.0]
    }
    calc_update = CalculationUpdate(**data)
    assert calc_update.inputs == [42.0, 7.0]

def test_calculation_update_no_fields():
    """Test that an empty update is allowed (i.e., no fields)."""
    calc_update = CalculationUpdate()
    assert calc_update.inputs is None

def test_calculation_response_valid():
    """Test creating a valid CalculationResponse schema."""
    data = {
        "id": uuid4(),
        "user_id": uuid4(),
        "type": "subtraction",
        "inputs": [20, 5],
        "result": 15.5,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    calc_response = CalculationResponse(**data)
    assert calc_response.id is not None
    assert calc_response.user_id is not None
    assert calc_response.type == "subtraction"
    assert calc_response.inputs == [20, 5]
    assert calc_response.result == 15.5

@pytest.mark.parametrize(
    "operation, inputs",
    [
        ("exponentiation", [2, 3]),
        ("exponentiation", [2, -2]),
        ("exponentiation", [9, 0.5]),
        ("modulus", [10, 3]),
        ("modulus", [-10, 3]),
        ("modulus", [10.5, 3]),
    ]
)
def test_advanced_calculation_create_valid(operation, inputs):
    """Test valid exponentiation and modulus schemas."""
    calc = CalculationCreate(
        type=operation,
        inputs=inputs,
        user_id=uuid4()
    )

    assert calc.type == operation
    assert calc.inputs == inputs
    assert calc.user_id is not None

@pytest.mark.parametrize(
    "operation, inputs",
    [
        ("exponentiation", [0, -1]),
        ("exponentiation", [-2, 0.5]),
        ("exponentiation", [10, 1000]),
        ("exponentiation", [2]),
        ("exponentiation", [2, 3, 4]),
        ("exponentiation", [float("inf"), 2]),
        ("modulus", [10, 0]),
        ("modulus", [10]),
        ("modulus", [10, 3, 2]),
        ("modulus", [10, float("nan")]),
    ]
)
def test_advanced_calculation_create_invalid(operation, inputs):
    """Test rejection of invalid advanced calculation inputs."""
    with pytest.raises(ValidationError):
        CalculationCreate(
            type=operation,
            inputs=inputs,
            user_id=uuid4()
        )

@pytest.mark.parametrize(
    "inputs",
    [
        [10],
        [float("inf"), 2],
        [10, float("nan")],
        ["invalid", 2],
    ]
)
def test_calculation_update_invalid_inputs(inputs):
    """Test rejection of invalid calculation updates."""
    with pytest.raises(ValidationError):
        CalculationUpdate(inputs=inputs)