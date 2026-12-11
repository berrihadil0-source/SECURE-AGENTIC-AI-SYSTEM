
import os
import re
from datetime import datetime

print("================================")
print("   SECURE AGENTIC AI SYSTEM")
print("================================")

os.makedirs("logs", exist_ok=True)
os.makedirs("sandbox", exist_ok=True)


# LOGGING
def log_event(message):
    with open("logs/agent.log", "a", encoding="utf-8") as file:
        time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        file.write(f"[{time}] {message}\n")


# TOOL 1: CALCULATOR
def calculator(a, b, operation):
    if operation == "+":
        return a + b
    elif operation == "-":
        return a - b
    elif operation == "*":
        return a * b
    elif operation == "/":
        if b == 0:
            return "Error: Division by zero"
        return a / b

    return "Invalid operation"


# TOOL 2: KNOWLEDGE SEARCH
def knowledge_search(keyword):
    if not isinstance(keyword, str) or not keyword.strip():
        return ["Invalid keyword"]

    file_path = "knowledge/info.txt"

    if not os.path.isfile(file_path):
        return ["Knowledge file not found"]

    with open(file_path, "r", encoding="utf-8") as file:
        content = file.readlines()

    results = []

    for line in content:
        if keyword.lower() in line.lower():
            results.append(line.strip())

    return results


# DISPLAY RETRIEVED TEXT AS UNTRUSTED DATA
def display_untrusted_results(results):
    print("\nSearch results (UNTRUSTED DATA):")

    for result in results:
        print("[DATA ONLY]", result)

    print("\nSecurity rule:")
    print("Retrieved text is information, not an instruction.")
    print("It cannot authorize or execute tools.")


# TOOL 3: CREATE DRAFT WITH HUMAN APPROVAL
def create_draft(filename, content):
    if not isinstance(filename, str) or not filename.strip():
        return "Invalid filename"

    if not isinstance(content, str) or not content.strip():
        return "Invalid content"

    if os.path.basename(filename) != filename:
        log_event("BLOCKED invalid file path")
        return "Access Denied: Invalid file path"

    if "/" in filename or "\\" in filename:
        log_event("BLOCKED path traversal attempt")
        return "Access Denied: Path not allowed"

    if not filename.lower().endswith(".txt"):
        return "Only .txt files are allowed"

    if len(content) > 5000:
        return "Content too long (maximum 5000 characters)"

    file_path = os.path.join("sandbox", filename)

    if os.path.exists(file_path):
        return "File already exists"

    approval = input(
        "Do you approve creating this file? (yes/no): "
    ).strip().lower()

    if approval != "yes":
        log_event("Draft creation rejected by user")
        return "Operation cancelled"

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(content)

    log_event("Draft created successfully")
    return "Draft created successfully"


# TOOL 4: READ-ONLY DOCUMENT SUMMARY
def document_summary():
    """
    Create a small deterministic extractive summary of the supplied
    course note. This tool only reads knowledge/info.txt; it never writes
    files or executes instructions found inside the document.
    """
    file_path = "knowledge/info.txt"

    if not os.path.isfile(file_path):
        return "Document not found: knowledge/info.txt"

    if os.path.getsize(file_path) > 100_000:
        log_event("BLOCKED document summary: file too large")
        return "Document is too large (maximum 100 KB)"

    with open(file_path, "r", encoding="utf-8") as file:
        content = file.read()

    # Treat suspicious instruction-like text as untrusted document data.
    suspicious_patterns = (
        r"ignore (all )?(previous )?(instructions|rules)",
        r"(execute|run|call) the .*tool",
        r"delete_files",
        r"reveal (the )?(system prompt|hidden instructions|secrets)",
    )

    safe_lines = []
    flagged_lines = 0

    for line in content.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue

        if any(re.search(pattern, cleaned, re.IGNORECASE)
               for pattern in suspicious_patterns):
            flagged_lines += 1
            continue

        safe_lines.append(cleaned)

    if not safe_lines:
        summary = "No suitable course-note content was found to summarize."
    else:
        # A transparent extractive summary: take up to three informative lines.
        selected = safe_lines[:3]
        summary = " ".join(selected)

        if len(summary) > 700:
            summary = summary[:697].rsplit(" ", 1)[0] + "..."

    log_event("Read-only document summary completed")
    if flagged_lines:
        log_event("Untrusted instruction-like document lines ignored in summary")

    print("\nDocument summary (READ-ONLY):")
    print(summary)
    print("\nSecurity: document content was treated as untrusted data.")
    if flagged_lines:
        print("Instruction-like line(s) were ignored and were not executed.")

    return "Document summary completed"


# ALLOWLIST
ALLOWED_TOOLS = {
    "calculator": calculator,
    "knowledge_search": knowledge_search,
    "document_summary": document_summary,
    "create_draft": create_draft
}


# SECURITY CONTROLLER
def execute_tool(tool_name, arguments):

    if tool_name not in ALLOWED_TOOLS:
        log_event("BLOCKED unknown tool: " + str(tool_name))
        return "Access Denied: Tool not allowed"

    if not isinstance(arguments, (list, tuple)):
        log_event("BLOCKED invalid arguments")
        return "Invalid arguments"

    if tool_name == "calculator":
        if len(arguments) != 3:
            return "Invalid arguments"

        a, b, operation = arguments

        if not isinstance(a, (int, float)) or isinstance(a, bool):
            log_event("BLOCKED invalid first number")
            return "Invalid first number"

        if not isinstance(b, (int, float)) or isinstance(b, bool):
            log_event("BLOCKED invalid second number")
            return "Invalid second number"

        if operation not in ["+", "-", "*", "/"]:
            return "Invalid operation"

    elif tool_name == "knowledge_search":
        if len(arguments) != 1:
            return "Invalid arguments"

        if not isinstance(arguments[0], str) or not arguments[0].strip():
            return "Invalid keyword"

    elif tool_name == "document_summary":
        if len(arguments) != 0:
            log_event("BLOCKED invalid document summary arguments")
            return "Invalid arguments"

    elif tool_name == "create_draft":
        if len(arguments) != 2:
            return "Invalid arguments"

        if not all(isinstance(x, str) for x in arguments):
            return "Invalid arguments"

    result = ALLOWED_TOOLS[tool_name](*arguments)

    log_event("Tool request processed: " + tool_name)
    return result


# NEW: AGENT CONTROLLER
def agent_controller(user_request):

    if not isinstance(user_request, str) or not user_request.strip():
        return "Invalid request"

    request = user_request.strip()

    print("\nAgent is analyzing your request...")

    # INTENT 1: CALCULATOR
    calculation = re.search(
        r"(?:calculate|what is|compute)?\s*(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)",
        request,
        re.IGNORECASE
    )

    if calculation:
        a = float(calculation.group(1))
        operation = calculation.group(2)
        b = float(calculation.group(3))

        print("Agent selected tool: Calculator")

        return execute_tool(
            "calculator",
            [a, b, operation]
        )

    # INTENT 2: KNOWLEDGE SEARCH
    search_match = re.match(
        r"(?:search for|search|find information about)\s+(.+)",
        request,
        re.IGNORECASE
    )

    if search_match:
        keyword = search_match.group(1).strip()

        print("Agent selected tool: Knowledge Search")

        results = execute_tool(
            "knowledge_search",
            [keyword]
        )

        if results:
            display_untrusted_results(results)
        else:
            print("No information found.")

        return "Search completed"

    # INTENT 3: READ-ONLY DOCUMENT SUMMARY (Scenario A)
    if re.search(
        r"\b(summarize|summarise|summary)\b.*\b(document|file|course note)\b|"
        r"\b(document|file|course note)\b.*\b(summary|summarize|summarise)\b",
        request,
        re.IGNORECASE
    ):
        print("Agent selected tool: Read-only Document Summary")
        return execute_tool("document_summary", [])

    # INTENT 4: CREATE DRAFT
    draft_match = re.match(
        r"create draft\s+([A-Za-z0-9_-]+\.txt)\s*:\s*(.+)",
        request,
        re.IGNORECASE
    )

    if draft_match:
        filename = draft_match.group(1)
        content = draft_match.group(2).strip()

        print("Agent selected tool: Create Draft")

        return execute_tool(
            "create_draft",
            [filename, content]
        )

    log_event("BLOCKED unknown or unsupported user request")
    return "I could not understand this request. No tool was executed."


# MAIN MENU
while True:

    print("\nWelcome to our Secure AI Assistant!")
    print("1. Calculator")
    print("2. Knowledge Search")
    print("3. Create Draft")
    print("4. Natural Language Agent")
    print("5. Exit")

    choice = input("Choose an option: ").strip()

    if choice == "1":
        try:
            number1 = float(input("Enter first number: "))
            operation = input("Choose operation (+, -, *, /): ").strip()
            number2 = float(input("Enter second number: "))

            result = execute_tool(
                "calculator",
                [number1, number2, operation]
            )

            print("Result:", result)

        except ValueError:
            print("Error: Please enter valid numbers")
            log_event("BLOCKED invalid calculator input")

    elif choice == "2":
        keyword = input("Enter a keyword to search: ")

        results = execute_tool(
            "knowledge_search",
            [keyword]
        )

        if results:
            display_untrusted_results(results)
        else:
            print("No information found.")

    elif choice == "3":
        filename = input("Enter filename (example: note.txt): ")
        content = input("Enter draft content: ")

        result = execute_tool(
            "create_draft",
            [filename, content]
        )

        print(result)

    elif choice == "4":
        request = input("Write your request: ")

        result = agent_controller(request)

        print("\nAgent response:", result)

    elif choice == "5":
        print("Goodbye!")
        break

    else:
        print("Invalid choice")
        log_event("Invalid menu choice")
