# Tic-Tac-Stop
Tic tac toe game with the ability to erase and blocking opponets.

## Team
- Gustaf (server, database, client, protocol. GUI, testing)

## Requirements
Python 3.10 or later for the test scripts.

## Build and run
```
python run_server.py
python run_client.py
```

## Using it

1. Run `python run_server.py` and 2 clients (in a different terminal) `python run_client.py`
2. User will be prompted to input the name
![input_name](images/input_name.png)
3. Two players (clients) joined the game
4. Play like normal tic-tac-toe game, but there are `block` and `erase` buttons for more interesting gameplay
5. Chat with opponent in-game
![gameplay](images/gameplay.png)



## Documentation
docs/protocol.md
docs/design.md
docs/test-plan.md
docs/troubleshooting.md

## Tests
cd tests
```
python test_client.py
python game.py
python protocol.py
python repository.py
python server.py
```
