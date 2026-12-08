"""The same kind of tests, written in Python. Run:  pytest examples/weather"""
from weather_agent import run

from tooltrail import expect, run_agent


def test_weather_uses_the_tool_with_the_right_city():
    result = run_agent(run, "What's the weather in Chennai?")
    expect(result).called("get_weather").called_with("get_weather", city="chennai").output_contains("sunny")


def test_no_tools_for_things_it_cannot_do():
    expect(run_agent(run, "Book me a flight")).at_most_calls(0).output_contains("sorry")
