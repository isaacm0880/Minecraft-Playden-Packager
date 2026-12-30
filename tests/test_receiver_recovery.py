"""Interrupted-session and restart regressions against the actual C receiver."""
import errno
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

import pytest

from minecraft_playden.network_protocol import Session
from minecraft_playden.operations import CancellationToken
from minecraft_playden.receiver_manager import (
    PairedReceiver, ReceiverError, identify, receiver_status, show_pairing_code, stop_receiver,
)
from test_network_receiver import receiver_binary, begin, wait_clean
from test_receiver_manager import managed, wait_receiver_idle


@pytest.fixture(scope='session')
def short_timeout_binary(receiver_binary, tmp_path_factory):
    binary = tmp_path_factory.mktemp('short-receiver') / 'receiver'
    root = Path(__file__).resolve().parents[1]
    flags = ['-O2']
    if os.environ.get('PLAYDEN_RECEIVER_SANITIZE') == '1':
        flags = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
    subprocess.run(['cc', '-std=c11', '-DHOST_TEST', '-DRECEIVER_IO_SECONDS=1',
                    '-Wall', '-Wextra', '-Werror', *flags,
                    str(root / 'ps5/receiver/main.c'), str(root / 'ps5/receiver/vendor/sha-256.c'),
                    '-o', str(binary)], capture_output=True, check=True)
    return binary


@pytest.mark.parametrize('ending', ['eof', 'reset', 'idle', 'trickle'])
def test_failed_data_session_cleans_stage_and_allows_authenticated_stop(managed, short_timeout_binary, ending, tmp_path):
    with managed(binary=short_timeout_binary) as running:
        with socket.create_connection(('127.0.0.1', running.port), timeout=2) as stream:
            session = Session(stream, CancellationToken(), timeout=2)
            session.authenticate(running.master)
            begin(session, 1, 1)
            assert receiver_status(running.owner).busy
            if ending == 'reset':
                stream.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
                stream.close()
            elif ending == 'eof':
                stream.shutdown(socket.SHUT_RDWR)
            elif ending == 'idle':
                time.sleep(1.5)
            else:
                # Socket-level idle timeouts alone never expire a trickling peer.
                for _ in range(18):
                    try:
                        stream.sendall(b'\x00')
                    except OSError:
                        break
                    time.sleep(.1)
        wait_receiver_idle(running.owner, timeout=3)
        wait_clean(running.sandbox)
        assert not (running.sandbox / 'internal' / 'Package').exists()
        # The same credential and listeners still work after session failure.
        with socket.create_connection(('127.0.0.1', running.port), timeout=2) as retry:
            Session(retry, CancellationToken(), timeout=2).authenticate(running.master)
        wait_receiver_idle(running.owner)
        from lan_fixtures import build_package
        from minecraft_playden.network_transfer import NetworkRequest
        from minecraft_playden.validator import validate
        package = build_package(tmp_path / 'retry-source')
        result = NetworkRequest(package, running.owner.host, running.master.hex(),
                                port=running.port).run()
        published = running.sandbox / 'internal' / package.name
        assert validate(published) == []
        assert result.destination.endswith('/' + package.name)
        assert package.is_dir()
        wait_receiver_idle(running.owner)
        stop_receiver(running.owner)
        assert running.process.wait(timeout=3) == 0


@pytest.mark.parametrize('logs', ['full', 'closed'])
def test_lost_loader_output_does_not_block_cleanup_or_control(receiver_binary, tmp_path, logs):
    read_log, write_log = os.pipe()
    read_key, write_key = os.pipe()
    process = subprocess.Popen([str(receiver_binary), '--test-root', str(tmp_path),
        '--bind', '127.0.0.1', '--port', '0', '--control-port', '0',
        '--test-credentials-fd', str(write_key)], pass_fds=(write_key,),
        stdout=write_log, stderr=subprocess.PIPE)
    os.close(write_key)
    try:
        credentials = os.read(read_key, 70)
        assert len(credentials) == 70
        banner = bytearray()
        while not banner.endswith(b'\n'):
            banner.extend(os.read(read_log, 1))
        fields = dict(field.split('=') for field in banner.decode().split()[1:])
        info = identify('127.0.0.1', int(fields['control_port']))
        owner = PairedReceiver('127.0.0.1', info, credentials[:32])
        if logs == 'full':
            os.set_blocking(write_log, False)
            with pytest.raises(BlockingIOError):
                while True:
                    os.write(write_log, bytes(4096))
        else:
            os.close(read_log)
            read_log = -1
        with socket.create_connection(('127.0.0.1', info.port), timeout=2) as stream:
            session = Session(stream, CancellationToken(), timeout=2)
            session.authenticate(owner.key)
            begin(session, 1, 1)
        wait_receiver_idle(owner, timeout=3)
        wait_clean(tmp_path)
        assert not (tmp_path / 'internal' / 'Package').exists()
        stop_receiver(owner)
        assert process.wait(timeout=3) == 0
    finally:
        for fd in (read_log, write_log, read_key):
            if fd >= 0:
                os.close(fd)
        if process.poll() is None:
            process.terminate()
        process.communicate(timeout=4)


def test_stop_redeploy_releases_lock_but_stale_identity_cannot_stop_new_receiver(managed, receiver_binary):
    with managed() as first:
        old = first.owner
        stop_receiver(old)
        first.process.wait(timeout=3)
        read_fd, write_fd = os.pipe()
        process = subprocess.Popen([str(receiver_binary), '--test-root', str(first.sandbox),
            '--bind', '127.0.0.1', '--port', str(first.port), '--control-port', str(first.control_port),
            '--test-credentials-fd', str(write_fd)], pass_fds=(write_fd,),
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.close(write_fd)
        try:
            secret = os.read(read_fd, 70)
            assert len(secret) == 70
            info = identify(old.host, first.control_port)
            assert info.session_id != old.info.session_id
            with pytest.raises(ReceiverError, match='session changed'):
                stop_receiver(old)
            new = PairedReceiver(old.host, info, secret[:32])
            assert not receiver_status(new).busy
            stop_receiver(new)
            assert process.wait(timeout=3) == 0
        finally:
            os.close(read_fd)
            if process.poll() is None:
                process.terminate()
            process.communicate(timeout=4)


def test_pairing_redisplay_is_local_rate_limited_and_cannot_renew_used_code(managed):
    from minecraft_playden.receiver_manager import pair_receiver
    with managed() as running:
        show_pairing_code('127.0.0.1', running.control_port)
        with pytest.raises(ReceiverError, match='10 seconds'):
            show_pairing_code('127.0.0.1', running.control_port)
        paired = pair_receiver('127.0.0.1', running.code, running.control_port)
        with pytest.raises(ReceiverError, match='expired, used, locked'):
            show_pairing_code('127.0.0.1', running.control_port)
        assert running.code not in ''.join(running.lines)
        stop_receiver(paired)


def test_pairing_redisplay_does_not_revive_expired_code(managed):
    with managed('--test-pairing-ttl', '0') as running:
        with pytest.raises(ReceiverError, match='expired'):
            show_pairing_code('127.0.0.1', running.control_port)
        assert receiver_status(running.owner).session_id == running.identity


@pytest.mark.parametrize('listener', ['data', 'control'])
def test_transient_listener_error_preserves_identity_and_accepts_new_sessions(managed, listener):
    with managed('--test-' + listener + '-select-errno', str(errno.ENETDOWN)) as running:
        info = receiver_status(running.owner)
        assert info.session_id == running.identity and info.build == 'recovery-1'
        with socket.create_connection(('127.0.0.1', running.port), timeout=2) as stream:
            Session(stream, CancellationToken(), timeout=2).authenticate(running.master)
        wait_receiver_idle(running.owner)
        stop_receiver(running.owner)


def test_lock_symlink_is_refused_without_touching_target(receiver_binary, tmp_path):
    target = tmp_path / 'unrelated'
    target.write_bytes(b'keep me')
    (tmp_path / 'receiver.lock').symlink_to(target)
    result = subprocess.run([str(receiver_binary), '--test-root', str(tmp_path),
        '--bind', '127.0.0.1', '--port', '0', '--control-port', '0'], capture_output=True, timeout=3)
    assert result.returncode == 1
    assert target.read_bytes() == b'keep me'


def test_original_session_expiry_closes_listeners_and_releases_ownership(managed, receiver_binary):
    with managed('--test-session-ttl', '1') as running:
        owner = running.owner
        assert receiver_status(owner).session_id == running.identity
        assert running.process.wait(timeout=4) == 0
        for port in (running.port, running.control_port):
            with pytest.raises(ConnectionRefusedError):
                socket.create_connection(('127.0.0.1', port), timeout=1)
        # A fresh process can reacquire the lock on the same console root.
        restarted = subprocess.run([str(receiver_binary), '--test-root', str(running.sandbox),
            '--bind', '127.0.0.1', '--port', str(running.port), '--control-port', str(running.control_port),
            '--test-session-ttl', '0'], capture_output=True, timeout=3)
        assert restarted.returncode == 0
        assert b'PDLAN/2' in restarted.stdout
