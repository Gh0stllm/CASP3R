// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import "./Layout.sol";

/// Local inference experiment. The caller supplies token IDs only.
/// The deployment must use the trusted export's SHA-256 digest.
contract Student is Layout {
    uint private constant CHUNK = 24575;
    uint private constant NONE = type(uint).max;
    address[] private pages;
    bytes32 public immutable root;

    constructor(address[] memory data, bytes32 expected) {
        require(data.length == (SIZE + CHUNK - 1) / CHUNK, "pages");
        for (uint i; i < data.length; ++i) {
            uint n = SIZE - CHUNK * i;
            require(data[i].code.length == 1 + (n < CHUNK ? n : CHUNK), "size");
            pages.push(data[i]);
        }
        root = expected;
        require(sha256(load()) == expected, "digest");
    }

    function load() private view returns (bytes memory model) {
        // The last unaligned read has a full word of padding.
        model = new bytes(SIZE + 32);
        assembly ("memory-safe") { mstore(model, SIZE) }
        for (uint i; i < pages.length; ++i) {
            address page = pages[i];
            uint off = i * CHUNK;
            uint n = SIZE - off;
            if (n > CHUNK) n = CHUNK;
            assembly ("memory-safe") { extcodecopy(page, add(add(model, 32), off), 1, n) }
        }
    }

    function u16(uint a) internal pure returns (uint x) {
        assembly ("memory-safe") { x := shr(240, mload(a)) }
    }

    function s8(uint a) internal pure returns (int x) {
        assembly ("memory-safe") { x := signextend(0, byte(0, mload(a))) }
    }

    function bias(uint a) internal pure returns (int x) {
        assembly ("memory-safe") { x := signextend(3, shr(224, mload(a))) }
    }

    // Only called for lengths 64, 96 and 192. The 8 byte loop is unrolled.
    function dot(uint a, int[] memory x) private pure returns (int acc) {
        assembly ("memory-safe") {
            let end := add(a, mload(x))
            let t := add(x, 32)
            for {} lt(a, end) { a := add(a, 8) t := add(t, 256) } {
                let w := mload(a)
                acc := add(acc, mul(signextend(0, byte(0, w)), mload(add(t, 0))))
                acc := add(acc, mul(signextend(0, byte(1, w)), mload(add(t, 32))))
                acc := add(acc, mul(signextend(0, byte(2, w)), mload(add(t, 64))))
                acc := add(acc, mul(signextend(0, byte(3, w)), mload(add(t, 96))))
                acc := add(acc, mul(signextend(0, byte(4, w)), mload(add(t, 128))))
                acc := add(acc, mul(signextend(0, byte(5, w)), mload(add(t, 160))))
                acc := add(acc, mul(signextend(0, byte(6, w)), mload(add(t, 192))))
                acc := add(acc, mul(signextend(0, byte(7, w)), mload(add(t, 224))))
            }
        }
    }

    function indexOf(uint p, uint id) internal pure returns (uint) {
        uint lo;
        uint hi = TYPES;
        while (lo < hi) {
            uint mid = (lo + hi) >> 1;
            uint key = u16(p + INPUTS + mid * 2);
            if (key == id) return mid + 1;
            if (key > id) hi = mid;
            else lo = mid + 1;
        }
        return 0;
    }

    function language(uint p, uint[] memory seq, uint n) internal pure virtual returns (uint token) {
        int[] memory x = new int[](192);
        int[] memory h = new int[](96);
        unchecked {
            for (uint j; j < n && j < 12; ++j) {
                uint row = p + EMB + 16 * indexOf(p, seq[n - 1 - j]);
                for (uint k; k < 16; ++k) x[(11 - j) * 16 + k] = s8(row + k);
            }
            for (uint j; j < 96; ++j) {
                uint row = p + HIDDEN + j * 196;
                int y = dot(row + 4, x) + bias(row);
                if (y > 0) h[j] = y;
            }
            int best = type(int).min;
            for (uint j; j < CLASSES; ++j) {
                uint row = p + HEAD + j * 102;
                int y = dot(row + 6, h) + bias(row + 2);
                if (y > best) {
                    best = y;
                    token = u16(row);
                }
            }
        }
    }

    function number(uint p, uint id) private pure returns (uint) {
        for (uint i; i < 64; ++i) if (u16(p + NUMBERS + i * 2) == id) return i;
        return NONE;
    }

    function joint(uint z, int ac, int ad, int bc, int bd) private pure returns (int y) {
        unchecked {
            y = ac * s8(z) + ad * s8(z + 2) + bc * s8(z + 4) + bd * s8(z + 6);
        }
    }

    function spectral(uint p, uint op, uint a, uint b) private pure returns (uint token) {
        int[] memory y = new int[](64);
        unchecked {
            for (uint i; i < 32; ++i) {
                uint l = p + BASIS + 64 * a + 2 * i;
                uint r = p + BASIS + 64 * b + 2 * i;
                uint z = p + COEFF + op * 256 + i * 8;
                int ac = s8(l) * s8(r);
                int ad = s8(l) * s8(r + 1);
                int bc = s8(l + 1) * s8(r);
                int bd = s8(l + 1) * s8(r + 1);
                y[2*i] = joint(z, ac, ad, bc, bd);
                y[2*i+1] = joint(z + 1, ac, ad, bc, bd);
            }
            int best = type(int).min;
            for (uint i; i < 64; ++i) {
                int score = dot(p + BASIS + i * 64, y);
                if (score > best) {
                    best = score;
                    token = u16(p + NUMBERS + i * 2);
                }
            }
        }
    }

    function route(uint p, uint[] memory s, uint n) private pure returns (uint) {
        if (n != 6 && n != 7) return NONE;
        uint g = p + GRAMMAR;
        if (s[0] != u16(g) || s[3] != u16(g + 2) || s[5] != u16(g + 4)) return NONE;
        if (n == 7 && s[6] != u16(g + 6)) return NONE;
        uint op;
        if (s[2] == u16(p + OPS + 2)) op = 1;
        else if (s[2] != u16(p + OPS)) return NONE;
        uint a = number(p, s[1]);
        uint b = number(p, s[4]);
        if (a == NONE || b == NONE) return NONE;
        if (op == 0 ? a < b : a > 63 - b) return NONE;
        if (n == 6) return u16(g + 6);
        return spectral(p, op, a, b);
    }

    function predict(uint[] calldata ids, uint count)
        external view returns (uint[] memory tokens, uint used, uint routes)
    {
        uint start = gasleft();
        uint n = ids.length;
        require(n > 0 && n <= 32 && count > 0 && count <= 4, "length");
        uint[] memory s = new uint[](n + count);
        for (uint i; i < n; ++i) {
            require(ids[i] < 64256, "id");
            s[i] = ids[i];
        }
        bytes memory model = load();
        require(sha256(model) == root, "digest");
        uint p;
        assembly ("memory-safe") { p := add(model, 32) }
        tokens = new uint[](count);
        for (uint i; i < count; ++i) {
            uint next = route(p, s, n);
            if (next == NONE) next = language(p, s, n);
            else routes |= uint(1) << i;
            s[n++] = next;
            tokens[i] = next;
            if (next == 1) {
                assembly ("memory-safe") { mstore(tokens, add(i, 1)) }
                break;
            }
        }
        used = start - gasleft();
    }
}
