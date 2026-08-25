from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights

# res = tavily_search("Best Hotels in India?")
# print(res)

res = search_flights("from pune to delhi")

print(res)