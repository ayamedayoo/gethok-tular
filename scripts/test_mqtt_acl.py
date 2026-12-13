"""Cek akses lintas kecamatan lewat broker TLS yang disiapkan test-acl.sh."""
import os
import socket
import sys
import time
from contextlib import ExitStack
from queue import Queue

import paho.mqtt.client as mqtt


def connected(stack, user, password, port, ca):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)
    client.username_pw_set(user, password)
    client.tls_set(ca_certs=ca)
    connections, subscriptions, deliveries, sent = Queue(), Queue(), Queue(), Queue()
    client.on_connect = lambda c, u, flags, rc, props: connections.put(rc)
    client.on_subscribe = lambda c, u, mid, codes, props: subscriptions.put(codes)
    client.on_message = lambda c, u, msg: deliveries.put(msg.topic)
    client.on_publish = lambda c, u, mid, rc, props: sent.put(rc)
    client.connect("localhost", port)
    client.loop_start()
    stack.callback(client.loop_stop)
    stack.callback(client.disconnect)
    assert not connections.get(timeout=5).is_failure, user
    client.subscribe("gt/v1/#", qos=1)
    assert not subscriptions.get(timeout=5)[0].is_failure, user
    return client, deliveries, sent


def publish(connection, topic, *, allowed=True):
    client, _, sent = connection
    client.publish(topic, "uji ACL", qos=1)
    result = sent.get(timeout=5)
    assert result.is_failure != allowed, (topic, result)


def main(port, ca):
    for _ in range(30):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                break
        except OSError:
            time.sleep(0.5)
    with ExitStack() as stack:
        backend = connected(stack, "backend", os.environ["MQTT_TEST_BACKEND"], port, ca)
        gateway = connected(stack, "gateway-3404170", os.environ["MQTT_TEST_GATEWAY"], port, ca)
        node = connected(stack, "node-3404180-wifi-tes", os.environ["MQTT_TEST_NODE"], port, ca)

        down_a = "gt/v1/3404170/down/alert"
        down_b = "gt/v1/3404180/down/sound"
        publish(backend, down_a)
        publish(backend, down_b)
        publish(backend, down_a)
        assert [gateway[1].get(timeout=5) for _ in range(2)] == [down_a, down_a]
        assert node[1].get(timeout=5) == down_b
        assert gateway[1].empty() and node[1].empty() and backend[1].empty()

        report_gateway = "gt/v1/3404170/up/report"
        report_node = "gt/v1/3404180/up/report/wifi-tes"
        publish(gateway, "gt/v1/3404180/up/report", allowed=False)
        publish(gateway, down_a, allowed=False)
        publish(gateway, report_gateway)
        publish(node, "gt/v1/3404170/up/report/wifi-tes", allowed=False)
        publish(node, "gt/v1/3404180/up/report", allowed=False)
        publish(node, "gt/v1/3404180/up/report/wifi-lain", allowed=False)
        publish(node, down_b, allowed=False)
        publish(node, report_node)
        assert [backend[1].get(timeout=5) for _ in range(2)] == [report_gateway, report_node]
        assert backend[1].empty() and gateway[1].empty() and node[1].empty()


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
