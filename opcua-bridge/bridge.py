import time
import json
import os
from opcua import Client
import paho.mqtt.client as mqtt

# Configuration
OPCUA_SERVER = os.getenv("OPCUA_SERVER", "192.168.1.148")
OPCUA_PORT = os.getenv("OPCUA_PORT", "4840")
OPCUA_URL = f"opc.tcp://{OPCUA_SERVER}:{OPCUA_PORT}/freeopcua/server/"

MQTT_BROKER = os.getenv("MQTT_BROKER", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_TOPIC_PREFIX = "factory"

# MQTT Client (paho-mqtt 2.x compatible)
mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, "OPC-UA-Bridge")
mqtt_connected = False

def on_mqtt_connect(client, userdata, flags, rc):
    global mqtt_connected
    if rc == 0:
        print("✅ MQTT broker connected")
        mqtt_connected = True
    else:
        print(f"❌ MQTT connection failed: {rc}")

mqtt_client.on_connect = on_mqtt_connect

print(f"🔄 Connecting to MQTT broker: {MQTT_BROKER}:{MQTT_PORT}")
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
mqtt_client.loop_start()

# Wait for MQTT connection
while not mqtt_connected:
    time.sleep(0.5)

print(f"🔄 Connecting to OPC-UA server: {OPCUA_URL}")

while True:
    try:
        opcua_client = Client(OPCUA_URL)
        opcua_client.connect()
        print("✅ OPC-UA server connected")
        
        # Get objects
        objects = opcua_client.get_objects_node()
        factory = objects.get_child(["2:SmartFactory"])
        
        cnc = factory.get_child(["2:CNC_Machine"])
        molding = factory.get_child(["2:Molding_Machine"])
        robot = factory.get_child(["2:Assembly_Robot"])
        factory_metrics = factory.get_child(["2:FactoryMetrics"])
        
        print("🔄 Starting data collection loop...\n")
        
        while True:
            timestamp = int(time.time())
            
            # CNC Machine
            cnc_data = {
                "machine_id": "CNC",
                "temperature": cnc.get_child(["2:Temperature"]).get_value(),
                "speed": cnc.get_child(["2:SpindleSpeed"]).get_value(),
                "status": cnc.get_child(["2:Status"]).get_value(),
                "production": cnc.get_child(["2:ProductionCount"]).get_value(),
                "errors": cnc.get_child(["2:ErrorCount"]).get_value(),
                "runtime": cnc.get_child(["2:RuntimeHours"]).get_value(),
                "timestamp": timestamp
            }
            
            # Molding Machine
            molding_data = {
                "machine_id": "Molding",
                "temperature": molding.get_child(["2:Temperature"]).get_value(),
                "pressure": molding.get_child(["2:Pressure"]).get_value(),
                "status": molding.get_child(["2:Status"]).get_value(),
                "production": molding.get_child(["2:ProductionCount"]).get_value(),
                "errors": molding.get_child(["2:ErrorCount"]).get_value(),
                "runtime": molding.get_child(["2:RuntimeHours"]).get_value(),
                "timestamp": timestamp
            }
            
            # Assembly Robot
            robot_data = {
                "machine_id": "Robot",
                "temperature": robot.get_child(["2:Temperature"]).get_value(),
                "speed": robot.get_child(["2:ArmSpeed"]).get_value(),
                "status": robot.get_child(["2:Status"]).get_value(),
                "production": robot.get_child(["2:ProductionCount"]).get_value(),
                "errors": robot.get_child(["2:ErrorCount"]).get_value(),
                "runtime": robot.get_child(["2:RuntimeHours"]).get_value(),
                "timestamp": timestamp
            }
            
            # Factory Metrics
            factory_data = {
                "total_production": factory_metrics.get_child(["2:TotalProduction"]).get_value(),
                "energy": factory_metrics.get_child(["2:EnergyConsumption"]).get_value(),
                "status": factory_metrics.get_child(["2:FactoryStatus"]).get_value(),
                "timestamp": timestamp
            }
            
            # Publish to MQTT
            mqtt_client.publish(f"{MQTT_TOPIC_PREFIX}/cnc", json.dumps(cnc_data))
            mqtt_client.publish(f"{MQTT_TOPIC_PREFIX}/molding", json.dumps(molding_data))
            mqtt_client.publish(f"{MQTT_TOPIC_PREFIX}/robot", json.dumps(robot_data))
            mqtt_client.publish(f"{MQTT_TOPIC_PREFIX}/metrics", json.dumps(factory_data))
            
            print(f"📤 [{time.strftime('%H:%M:%S')}] Published to MQTT - "
                  f"CNC:{cnc_data['status']}, "
                  f"Molding:{molding_data['status']}, "
                  f"Robot:{robot_data['status']}")
            
            time.sleep(5)
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("🔄 Reconnecting in 10 seconds...")
        try:
            opcua_client.disconnect()
        except:
            pass
        time.sleep(10)
