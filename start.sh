#!/bin/bash

echo "Starting OAuth2 Server and Client..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Start the Flask server in the background
python server.py > server.log 2>&1 &
SERVER_PID=$!
echo "Server started with PID: $SERVER_PID"

# Start the Streamlit client in the background
streamlit run client.py > client.log 2>&1 &
CLIENT_PID=$!
echo "Client started with PID: $CLIENT_PID"

# Save PIDs to a file for stop.sh
echo "$SERVER_PID" > .pids
echo "$CLIENT_PID" >> .pids

echo "Applications are running in the background."
echo "View unified logs with: tail -f app.log"
echo "Run ./stop.sh to stop the applications."
