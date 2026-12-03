from agents.sql_agent import generate_sql

question = "Show all employees from the IT department."

sql = generate_sql(question)

print("Generated SQL:")
print(sql)