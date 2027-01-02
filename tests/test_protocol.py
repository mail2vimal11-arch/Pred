"""Protocol tests: envelopes, result chunking, handshake helpers."""
import hashlib

import pytest

from rudra import protocol as p


class TestEnvelope:
    def test_roundtrip(self):
        e = p.Envelope(type=p.M_TASK, payload={"module": "fs.list", "path": "/tmp"},
                       src="server", reply_to="abc")
        e2 = p.Envelope.from_json(e.to_json())
        assert e2.type == e.type
        assert e2.payload == e.payload
        assert e2.id == e.id
        assert e2.src == e.src
        assert e2.reply_to == e.reply_to

    def test_bad_version(self):
        raw = p.Envelope(type=p.M_ACK).to_json().replace(b'"v":1', b'"v":9')
        with pytest.raises(ValueError):
            p.Envelope.from_json(raw)


class TestBuildResult:
    def test_meta_only(self):
        payload, chunks = p.build_result("t1", p.S_OK, meta={"ok": True})
        assert chunks == []
        assert payload["data_b64"] is None
        assert payload["chunks"] == 0
        assert payload["size"] == 0

    def test_inline_small(self):
        data = b"x" * 100
        payload, chunks = p.build_result("t1", p.S_OK, data=data)
        assert chunks == []
        assert payload["data_b64"] is not None
        assert p.b64d(payload["data_b64"]) == data
        assert payload["sha256"] == hashlib.sha256(data).hexdigest()
        assert payload["size"] == 100

    def test_chunked_boundary(self):
        # exactly one chunk of data -> inline; two chunks -> chunked
        data = b"y" * (p.DEFAULT_CHUNK_SIZE + 1)
        payload, chunks = p.build_result("t1", p.S_OK, data=data)
        assert payload["chunks"] == 2
        assert payload["data_b64"] is None
        assert [seq for seq, _ in chunks] == [1, 2]
        reassembled = b"".join(part for _, part in chunks)
        assert reassembled == data
        assert payload["sha256"] == hashlib.sha256(data).hexdigest()
        assert payload["size"] == len(data)

    def test_custom_chunk_size(self):
        data = b"z" * 10
        payload, chunks = p.build_result("t1", p.S_OK, data=data, chunk_size=3)
        assert payload["chunks"] == 4
        assert [len(part) for _, part in chunks] == [3, 3, 3, 1]


class TestChunkAssembler:
    def test_reassembly(self):
        data = b"0123456789" * 2000  # 20000 bytes
        payload, chunks = p.build_result("t1", p.S_OK, data=data, chunk_size=7000)
        asm = p.ChunkAssembler(payload["chunks"], payload["sha256"], payload["size"])
        done = False
        for seq, part in chunks:
            done = asm.add(seq, part)
        assert done
        assert asm.finalize() == data

    def test_out_of_range_seq(self):
        asm = p.ChunkAssembler(2, None, 0)
        with pytest.raises(ValueError):
            asm.add(3, b"x")

    def test_duplicate_seq(self):
        asm = p.ChunkAssembler(2, None, 0)
        asm.add(1, b"a")
        with pytest.raises(ValueError):
            asm.add(1, b"b")

    def test_incomplete(self):
        asm = p.ChunkAssembler(2, None, 0)
        asm.add(1, b"a")
        with pytest.raises(ValueError):
            asm.finalize()

    def test_sha_mismatch(self):
        asm = p.ChunkAssembler(1, "0" * 64, 1)
        asm.add(1, b"a")
        with pytest.raises(ValueError):
            asm.finalize()

    def test_size_mismatch(self):
        data = b"abc"
        digest = hashlib.sha256(data).hexdigest()
        asm = p.ChunkAssembler(1, digest, 4)  # wrong size
        asm.add(1, data)
        with pytest.raises(ValueError):
            asm.finalize()


class TestHandshake:
    def test_roundtrip(self):
        obj = {"type": "hello", "agent_id": "x", "nonce": "nA=="}
        assert p.decode_handshake(p.encode_handshake(obj)) == obj
