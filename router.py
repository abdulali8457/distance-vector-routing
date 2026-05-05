# Distance Vector Routing Simulation
# This program runs only one router instance at a time.
# Each router communicates and exchanges routing table updates with its neighbours.
import socket
import threading
import json
import sys
import time

HOST = "127.0.0.1"     # address of localhost to test on one machine

with open("config.json", "r") as f:   # Load router settings from the JSON configuration file
    config = json.load(f)

router_name = sys.argv[1]
routers = config["routers"]

my_port = routers[router_name]["port"]
neighbors = routers[router_name]["neighbors"]

routing_table = {}           # Create the starting routing table for this router

for r in routers:
    if r == router_name:
        routing_table[r] = (0, router_name)     # cost to itself is 0
    elif r in neighbors:
        routing_table[r] = (neighbors[r], r)      # the direct neighbour route

    else:  # unknown route at startup
        routing_table[r] = (9999, "-")



# Function to print the current routing table of this router
# It prints destination, cost and next hop in a readable format
def show_table():
    print("\nRouting Table for Router", router_name)
    print("Destination | Cost | Next Hop")

    for dest in routing_table:
        cost, hop = routing_table[dest]  # Get cost and next hop for each destination
        print(dest, "         |", cost, "   |", hop)       # Print each route in table format
    print("-" * 30)



# This function handles incoming routing updates from neighbours
# It receives routing data, decodes it, and updates the routing table if a better path is found

def handle_client(conn):

    global routing_table
    data = conn.recv(4096).decode()   # Receive routing data from neighbour
    received = json.loads(data) # Convert JSON string into Python dictionary   

    sender = received["router"] # Identify which router sent the the update
    table = received["table"]    # Extract the routing table sent by neighbour


    cost_to_sender = neighbors[sender]  # Get cost to reach the sender router from config
    updated = False

    for dest in table:   # Check if routes from neighbour give a better path than current ones
        new_cost = cost_to_sender + table[dest][0]   # Add the cost to reach the sender with the cost they reported

        if new_cost < routing_table[dest][0]:      # If this new path is shorter, update our routing table
            routing_table[dest] = (new_cost, sender)
            updated = True

    if updated: # If any changes were made, print updated routing table
        print("\nUpdated routes from", sender)
        show_table()

    conn.close() # Close the connection after processing   

def server():    # Keeps the router listening and creates a thread to handle each incoming connection

    s = socket.socket()         # Create a socket for communication
    s.bind((HOST, my_port))       # Bind socket to this router's port
    s.listen(5)          # Start listening for incoming connections

    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn,)).start()              # Handle each incoming connection in a new thread

def send_updates():       # Sends routing updates to neighboursevery few seconds
    while True:
        packet = {                    # Put router name and routing table into a packet to send
            "router": router_name,
            "table": routing_table
            }

        for n in neighbors:          # Loop through neighbours and send them our routing table
            try:
                port = routers[n]["port"]         # Get the port number of the neighbour from config file
                s = socket.socket()                # Open connection to the neighbour router
                s.connect((HOST, port))
                s.send(json.dumps(packet).encode())      # Send routing table data in JSON format
                s.close()      # Close connection after sending

            except:   # Skip if neighbour is not running
                pass

        time.sleep(5)      # Wait a few seconds before sending updates again

threading.Thread(target=server, daemon=True).start()   # Start the router server in background thread

print("Starting router", router_name, "on port", my_port)

show_table()   # Display initial routing table
send_updates()    # Start sending updates continuously