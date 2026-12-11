
#!/usr/bin/env python

"""
Case C: Hospital / Medical Center
SWDENET Midterm Project
Mininet VM - Python 2.7
OpenFlow 1.3 + Ryu Controller
"""

from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.link import TCLink
from mininet.cli import CLI
from mininet.log import setLogLevel, info
import time
import subprocess


def createHospitalNetwork():

    info('\n*** Creating Hospital SDN Network ***\n')

    net = Mininet(
        controller=None,
        switch=OVSSwitch,
        link=TCLink,
        autoSetMacs=True,
        build=False
    )

    # Ryu Controller
    info('*** Adding Ryu Controller ***\n')

    net.addController(
        'c0',
        controller=RemoteController,
        ip='127.0.0.1',
        port=6653
    )

    # Five OpenFlow 1.3 switches
    info('*** Adding Hospital Switches ***\n')

    s1 = net.addSwitch('s1', dpid='0000000000000001',
                       protocols='OpenFlow13')
    s2 = net.addSwitch('s2', dpid='0000000000000002',
                       protocols='OpenFlow13')
    s3 = net.addSwitch('s3', dpid='0000000000000003',
                       protocols='OpenFlow13')
    s4 = net.addSwitch('s4', dpid='0000000000000004',
                       protocols='OpenFlow13')
    s5 = net.addSwitch('s5', dpid='0000000000000005',
                       protocols='OpenFlow13')

    # Hospital zones and host generation
    info('*** Generating 20 Hospital Hosts ***\n')

    zones = [
        ('ehr', s1, 1, 100, '2ms'),
        ('er', s2, 5, 20, '5ms'),
        ('lab', s3, 9, 20, '5ms'),
        ('pharm', s4, 13, 20, '5ms'),
        ('wait', s5, 17, 5, '20ms')
    ]

    for zone, switch, first_ip, bandwidth, delay in zones:
        for i in range(4):

            host_number = first_ip + i

            host = net.addHost(
                '%s%d' % (zone, i + 1),
                ip='10.10.0.%d/24' % host_number
            )

            net.addLink(
                host,
                switch,
                cls=TCLink,
                bw=bandwidth,
                delay=delay
            )

    # Primary backbone links
    info('*** Creating Primary Backbone Links ***\n')

    net.addLink(s1, s2, cls=TCLink, bw=100, delay='2ms')
    net.addLink(s1, s3, cls=TCLink, bw=100, delay='2ms')
    net.addLink(s1, s4, cls=TCLink, bw=100, delay='2ms')
    net.addLink(s1, s5, cls=TCLink, bw=100, delay='2ms')

    # Redundant link creates a physical loop
    info('*** Creating Redundant Backup Link ***\n')

    net.addLink(s2, s3, cls=TCLink, bw=100, delay='2ms')

    # Build and start network
    info('*** Starting Hospital Network ***\n')

    net.build()
    net.start()

    # Enable Spanning Tree Protocol on all switches
    info('*** Enabling STP on All Switches ***\n')

    for switch in [s1, s2, s3, s4, s5]:
        subprocess.call([
            'ovs-vsctl',
            'set',
            'Bridge',
            switch.name,
            'stp_enable=true'
        ])

    info('*** Waiting for STP Convergence ***\n')
    time.sleep(35)

    info('\n*** HOSPITAL SDN NETWORK READY ***\n')
    info('*** 5 Switches and 20 Hosts Created ***\n')
    info('*** OpenFlow 1.3 Enabled ***\n')
    info('*** Ryu Controller Connected if Available ***\n')
    info('*** STP Enabled ***\n\n')

    # Interactive Mininet terminal
    CLI(net)

    info('*** Stopping Hospital Network ***\n')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    createHospitalNetwork()
