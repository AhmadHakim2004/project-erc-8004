from collections.abc import Callable

from strands import tool as strands_tool

TOOL_REGISTRY: list[Callable] = []

"""
    here lies all the tools, you'd most likely work with this file
"""


def tool(*args, **kwargs):
    if args and callable(args[0]) and len(args) == 1 and not kwargs:
        wrapped = strands_tool(args[0])
        TOOL_REGISTRY.append(wrapped)
        return wrapped

    def decorator(func):
        wrapped = strands_tool(*args, **kwargs)(func)
        TOOL_REGISTRY.append(wrapped)
        return wrapped

    return decorator


def random_tool():
    """
        this is a ranodm tool, try your luck here
    """

    return 1

# Define a custom tool as a Python function using the @tool decorator
@tool
def letter_counter(word: str, letter: str) -> int:
    """
    Count occurrences of a specific letter in a word.

    Args:
        word (str): The input word to search in
        letter (str): The specific letter to count

    Returns:
        int: The number of occurrences of the letter in the word
    """
    if not isinstance(word, str) or not isinstance(letter, str):
        return 0

    if len(letter) != 1:
        raise ValueError("The 'letter' parameter must be a single character")

    return word.lower().count(letter.lower())

@tool
def query_agent_uri(contract_addr: str, keywords: list[str]) -> list[str]:
    """
    calls identity registary for contract address

    args:
        contract_addr (str): the contract address that holds identity registry
        keywords (list[str]): list of keywords you are looking for in the agent
    
    returns:
        list[str]: list of agents that match your query
    """

    #TODO: implement the function
    return ["placeholder1", "placeholder2"]

@tool
def query_agent_reputation(contract_addr: str, URI: str) -> int: 
    """
    calls reputation registary for contract address

    args:
        contract_addr (str): the contract address that holds reputation registry
        URI (str): agent uri
    
    returns:
        int: agent reputation score
    """

    #TODO: implment the function
    return 0


@tool
def verify_agent_response(contract_addr: str, URI: str, response: dict) -> int:
    """
    calls validation registary for contract address

    args:
        contract_addr (str): the contract address that holds reputation registry
        URI (str): agent uri
        response (dict): json response to verify 
    
    returns:
        int: success or not
    """

    #TODO: implment the function
    return 0

@tool
def update_agent_reputation(contract_addr: str, URI: str, rating: int) -> int:
    """
    calls reputation registary for contract address

    args:
        contract_addr (str): the contract address that holds reputation registry
        URI (str): agent uri
        rating (int): rating for this contract
    
    returns:
        int: agent reputation score
    """

    #TODO: implment the function
    return 0
