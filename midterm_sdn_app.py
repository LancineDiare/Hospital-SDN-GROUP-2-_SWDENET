#!/usr/bin/env python2.7
"""Group 2 hospital SDN lab console. Uses only Ryu HTTP/JSON calls."""
from __future__ import print_function

import json
import socket
import time

try:
    from urllib.request import Request, urlopen
    from urllib.error import URLError
    prompt = input
except ImportError:
    from urllib2 import Request, urlopen, URLError
    prompt = raw_input

REST_URL = 'http://127.0.0.1:8080'
FIREWALL_COOKIE = 0x20001
QUARANTINE_COOKIE = 0x20002
QUARANTINE_PRIORITY = 60000
QUARANTINE_SECONDS = 15
POLL_SECONDS = 1


def rest(path, payload=None):
    url = REST_URL + '/stats/' + path
    request = Request(url)
    if payload is not None:
        request = Request(url, json.dumps(payload).encode('utf-8'),
                          {'Content-Type': 'application/json'})
    response = urlopen(request, timeout=5)
    try:
        body = response.read()
    finally:
        response.close()
    return json.loads(body.decode('utf-8')) if body else None


def number(label, minimum, maximum, default=None):
    value = prompt(label).strip()
    if not value and default is not None:
        return default
    result = int(value)
    if not minimum <= result <= maximum:
        raise ValueError('Enter a value from {} to {}.'.format(minimum, maximum))
    return result


def address(label):
    value = prompt(label).strip()
    try:
        return socket.inet_ntop(socket.AF_INET, socket.inet_pton(socket.AF_INET, value))
    except socket.error:
        raise ValueError('Enter a dotted-decimal IPv4 address.')


def switch_rows(kind, dpid):
    result = rest('{}/{}'.format(kind, dpid))
    return result[str(dpid)]


def switch_id():
    dpid = number('Switch DPID (decimal): ', 1, (1 << 64) - 1)
    if dpid not in rest('switches'):
        raise ValueError('Switch {} is not connected.'.format(dpid))
    return dpid


def pair_match():
    return {'eth_type': 2048, 'ipv4_src': address('Source IPv4: '),
            'ipv4_dst': address('Destination IPv4: ')}


def telemetry():
    switches = sorted(rest('switches'))
    print('Connected switches: {}'.format(len(switches)))
    for dpid in switches:
        print('\nDPID {} | active flows: {}'.format(
            dpid, len(switch_rows('flow', dpid))))
        print('{:>10} {:>14} {:>14}'.format('Port', 'RX packets', 'TX packets'))
        for port in switch_rows('port', dpid):
            print('{:>10} {:>14} {:>14}'.format(
                port['port_no'], port['rx_packets'], port['tx_packets']))


def block():
    dpid = switch_id()
    match = pair_match()
    priority = number('Priority [10000]: ', 2, QUARANTINE_PRIORITY - 1, 10000)
    timeout = number('Hard timeout in seconds [0 = permanent]: ', 0, 65535, 0)
    rest('flowentry/add', {'dpid': dpid, 'table_id': 0, 'cookie': FIREWALL_COOKIE,
                          'priority': priority, 'hard_timeout': timeout,
                          'match': match, 'actions': []})
    print('Block requested for DPID {} at priority {}.'.format(dpid, priority))


def unblock():
    dpid = switch_id()
    match = pair_match()
    removed = False
    # Match Ryu's canonical and legacy names in the stats reply.
    for flow in switch_rows('flow', dpid):
        if flow['cookie'] != FIREWALL_COOKIE:
            continue
        actual = flow['match']
        src = actual.get('ipv4_src', actual.get('nw_src', ''))
        dst = actual.get('ipv4_dst', actual.get('nw_dst', ''))
        if src.split('/')[0] != match['ipv4_src'] or dst.split('/')[0] != match['ipv4_dst']:
            continue
        rest('flowentry/delete_strict', {
            'dpid': dpid, 'table_id': flow['table_id'], 'cookie': FIREWALL_COOKIE,
            'cookie_mask': (1 << 64) - 1, 'priority': flow['priority'], 'match': match})
        print('Unblock requested at priority {}.'.format(flow['priority']))
        removed = True
    if not removed:
        print('No active firewall rule found for that IP pair.')


def rx_count(dpid, port_no):
    for port in switch_rows('port', dpid):
        if str(port['port_no']) == str(port_no):
            return int(port['rx_packets'])
    raise ValueError('Port {} was not returned by DPID {}.'.format(port_no, dpid))


def quarantine():
    dpid = switch_id()
    port_no = number('Monitored OpenFlow port: ', 1, 0xfffffeff)
    match = pair_match()
    match['in_port'] = port_no
    threshold = number('RX spike threshold in packets per second: ', 1, 1000000000)
    previous = rx_count(dpid, port_no)
    sampled_at = time.time()
    until = None
    print('Monitoring DPID {} port {}. Ctrl+C returns to the menu.'.format(dpid, port_no))
    while True:
        time.sleep(POLL_SECONDS)
        current = rx_count(dpid, port_no)
        now = time.time()
        rate = max(0, current - previous) / max(now - sampled_at, 0.001)
        previous, sampled_at = current, now
        print('Port {} | RX total {} | {:.1f} packets/s'.format(port_no, current, rate))
        if until is not None:
            if now >= until:
                print('Quarantine timeout elapsed. Monitoring resumed.')
                until = None
            continue
        if rate > threshold:
            rest('flowentry/add', {
                'dpid': dpid, 'table_id': 0, 'cookie': QUARANTINE_COOKIE,
                'priority': QUARANTINE_PRIORITY, 'hard_timeout': QUARANTINE_SECONDS,
                'match': match, 'actions': []})
            until = time.time() + QUARANTINE_SECONDS
            print('QUARANTINE ALERT: {:.1f} packets/s on port {}. '
                  'IPv4 drop requested for {} seconds.'.format(
                      rate, port_no, QUARANTINE_SECONDS))


def main():
    actions = {'1': telemetry, '2': block, '3': unblock, '4': quarantine}
    while True:
        print('\nHospital SDN Console\n'
              '1. Organization network telemetry\n'
              '2. Enforce firewall policy\n'
              '3. Lift firewall policy\n'
              '4. Automated threat quarantine\n'
              '0. Exit')
        try:
            choice = prompt('Select an option: ').strip()
            if choice == '0':
                return
            if choice not in actions:
                print('Select a number from 0 to 4.')
                continue
            try:
                actions[choice]()
            except KeyboardInterrupt:
                print('\nOperation stopped. Any timed rule expires on the switch.')
            except (URLError, ValueError, KeyError, socket.error) as error:
                print('Operation failed: {}'.format(error))
        except (EOFError, KeyboardInterrupt):
            return


if __name__ == '__main__':
    main()
