"""A tiny example agent with two tools. It uses simple rules instead of an LLM,
so anyone can try tooltrail in seconds, with no API key."""
import re

from tooltrail import Recorder

WEATHER = {"bengaluru": "cloudy, 24 C", "chennai": "sunny, 31 C", "delhi": "hazy, 18 C"}
RATES = {"USD": 88.0, "EUR": 95.0}  # made-up rates for the demo


def get_weather(city: str) -> str:
    return WEATHER[city.lower()]


def convert_to_inr(amount: float, currency: str) -> float:
    return amount * RATES[currency.upper()]


def run(message: str):
    rec = Recorder()  # a new recorder for every run
    weather, convert = rec.tool(get_weather), rec.tool(convert_to_inr)
    text = message.lower()

    if "weather" in text:
        city = next((name for name in WEATHER if name in text), None)
        if city is None:
            return rec.result("Which city? I know Bengaluru, Chennai and Delhi.")
        return rec.result(f"The weather in {city.title()} is {weather(city)}.")

    money = re.search(r"(\d+(?:\.\d+)?)\s*(usd|eur)\b", text)
    if money and ("inr" in text or "rupee" in text):
        amount, currency = float(money.group(1)), money.group(2).upper()
        return rec.result(f"{amount:g} {currency} is about Rs {convert(amount, currency):,.0f}.")

    return rec.result("Sorry, I can only help with the weather and currency conversion.")
