# Simulator

The phone on a web page, with the [AI interface](../docs/ai-interface.md) beside it. Python 3.10 or newer; nothing to install.
It listens on your own computer only, and nothing in it is real: no radio, sensor, speech or call.

```sh
python3 sim/server.py                              # prints the phone's address and the AI's key
POCKETCRAFT_KEY=the-key python3 sim/demo.py        # a script in the place of an AI; answer on the phone
python3 sim/server.py --confirm calls messages     # the phone asks before every call and message
python3 -m unittest discover -s tests
```

To let an AI assistant use it, add a stdio MCP server to the assistant: the command `python3`, the argument
`/full/path/sim/mcp_server.py` and the environment variable `POCKETCRAFT_KEY`. Then ask it, for example, to find out how bright
it is and to show that on the phone. Keep the phone's address from the AI: it holds the owner's key.
