Use all 5 MCP tools in this order:

1. Use sequential-thinking to plan the full approach before doing anything.

2. Use the filesystem MCP to scan C:/Users/Edan/OneDrive/Desktop/Official test and map every file, what it does, and how files connect.

3. Use the github MCP to check recent commit history and find what changed, what was added, and what might be untested.

4. Use the memory MCP to store the file map and GitHub findings so the test agent can access them later.

5. Use playwright to open the app in a real browser, click through every screen, and document every page, button, and user flow.

6. Use the memory MCP again to store the Playwright findings alongside the file map.

7. Using everything in memory, write a complete test suite covering every user flow, save each test file into the project using the filesystem MCP.

Deliver: a complete file map, list of every user flow, and all test files written and saved.
