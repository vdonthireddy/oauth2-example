#!/bin/bash

echo "Stopping OAuth2 Server and Client..."

if [ -f .pids ]; then
    # Read PIDs from the file
    SERVER_PID=$(sed -n '1p' .pids)
    CLIENT_PID=$(sed -n '2p' .pids)

    # Kill the processes if they exist
    if kill -0 $SERVER_PID 2>/dev/null; then
        kill $SERVER_PID
        echo "Stopped Server (PID: $SERVER_PID)"
    else
        echo "Server (PID: $SERVER_PID) is not running."
    fi

    if kill -0 $CLIENT_PID 2>/dev/null; then
        kill $CLIENT_PID
        echo "Stopped Client (PID: $CLIENT_PID)"
    else
        echo "Client (PID: $CLIENT_PID) is not running."
    fi

    # Clean up the .pids file
    rm .pids
    echo "Cleanup complete."
else
    echo "No .pids file found. Are the applications currently running?"
fi
