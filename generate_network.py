#!/usr/bin/env python3
"""
Generates the SUMO network file for Silk Board Junction.
Run this script once to create silkboard_junction.net.xml in the current directory.
"""

import os

network_xml = """<?xml version="1.0" encoding="UTF-8"?>
<net version="1.16" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/net_file.xsd">
    <location netOffset="0.00,0.00" convBoundary="0.00,0.00,1000.00,1000.00" origBoundary="-10000000.00,-10000000.00,10000000.00,10000000.00" projParameter="!"/>
    <node id="N" x="500.00" y="1000.00" type="priority"/>
    <node id="S" x="500.00" y="0.00" type="priority"/>
    <node id="E" x="1000.00" y="500.00" type="priority"/>
    <node id="W" x="0.00" y="500.00" type="priority"/>
    <node id="center" x="500.00" y="500.00" type="traffic_light"/>
    <tlLogic id="TL_center" type="static" programID="0" offset="0">
        <phase duration="30" state="gggggggg"/>
        <phase duration="30" state="rrrrrrrr"/>
    </tlLogic>
    <edge id="N_to_C_0" from="N" to="center" priority="2" speed="13.89" numLanes="2"/>
    <edge id="C_to_S_0" from="center" to="S" priority="2" speed="13.89" numLanes="2"/>
    <edge id="S_to_C_0" from="S" to="center" priority="2" speed="13.89" numLanes="2"/>
    <edge id="C_to_N_0" from="center" to="N" priority="2" speed="13.89" numLanes="2"/>
    <edge id="E_to_C_0" from="E" to="center" priority="2" speed="13.89" numLanes="2"/>
    <edge id="C_to_W_0" from="center" to="W" priority="2" speed="13.89" numLanes="2"/>
    <edge id="W_to_C_0" from="W" to="center" priority="2" speed="13.89" numLanes="2"/>
    <edge id="C_to_E_0" from="center" to="E" priority="2" speed="13.89" numLanes="2"/>
</net>"""

try:
    with open("silkboard_junction.net.xml", "w") as f:
        f.write(network_xml)
    print("✅ SUCCESS! Created silkboard_junction.net.xml")
    print(f"   File size: {os.path.getsize('silkboard_junction.net.xml')} bytes")
    print(f"   Location: {os.path.abspath('silkboard_junction.net.xml')}")
except Exception as e:
    print(f"❌ ERROR: {e}")
