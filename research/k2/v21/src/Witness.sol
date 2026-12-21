// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// The authenticated 16-bit stripes are supplied in the call or read from
/// ordinary data contracts. The same page proof covers both paths.
contract Witness {
    address immutable a;
    address immutable b;
    address immutable c;

    constructor(address x, address y, address z) {
        a = x;
        b = y;
        c = z;
    }
    bytes32 constant ROOT = 0x61eee3374f2ff3c8e551550c13dcf26abf9de3d1cef1458fe46dd245ded8a946;
    bytes32 constant dictionary = 0x20c150e3eeb9f94f71b301af86db8df42bb2f8cfc23a877206df28a0a4a08dfd;

    function copy(address source, uint256 dst, uint256 n) internal view {
        assembly ("memory-safe") {
            if iszero(eq(extcodesize(source), add(n, 1))) { revert(0, 0) }
            extcodecopy(source, dst, 1, n)
        }
    }

    function fetch(bytes calldata payload, uint256 cursor, bool cached, bytes memory page, uint256 size)
        private
        view
        returns (uint256)
    {
        uint256 p;
        assembly ("memory-safe") {
            mstore(page, size)
            p := add(page, 32)
        }
        if (!cached) {
            require(cursor + size <= payload.length);
            assembly ("memory-safe") { calldatacopy(p, add(payload.offset, cursor), size) }
            return cursor + size;
        }
        while (size != 0) {
            uint256 n = size > 24575 ? 24575 : size;
            address source = address(uint160(uint256(bytes32(payload[cursor:cursor + 32]))));
            copy(source, p, n);
            size -= n;
            p += n;
            cursor += 32;
        }
        return cursor;
    }

    function verify(uint256 index, uint256 width, uint256 rows, bytes memory page, bytes calldata proof) private pure {
        bytes32 h = sha256(abi.encode(width, rows, sha256(page)));
        for (uint256 i; i < 13; i++) {
            bytes32 sibling = bytes32(proof[i * 32:i * 32 + 32]);
            h = (index & 1) == 0 ? sha256(abi.encode(h, sibling)) : sha256(abi.encode(sibling, h));
            index >>= 1;
        }
        require(h == ROOT, "proof");
    }

    // Each page consists of eight-column strips. Reuse eight input words
    // across the full row set. Committed 16-bit values are byte offsets
    // into a signed 64-bit dictionary at memory address 1024.
    function dot(
        bytes memory page,
        bytes memory input,
        bytes memory answer,
        uint256 offset,
        uint256 width,
        uint256 rows
    ) private pure {
        assembly ("memory-safe") {
            let p := add(page, 32)
            let start := add(add(answer, 32), shl(5, offset))
            let last := add(start, shl(5, rows))
            let end := add(add(input, 32), shl(5, width))
            for { let x := add(input, 32) } lt(x, end) { x := add(x, 256) } {
                let a0 := mload(add(x, 0))
                let a1 := mload(add(x, 32))
                let a2 := mload(add(x, 64))
                let a3 := mload(add(x, 96))
                let a4 := mload(add(x, 128))
                let a5 := mload(add(x, 160))
                let a6 := mload(add(x, 192))
                let a7 := mload(add(x, 224))
                for { let z := start } lt(z, last) { z := add(z, 32) } {
                    let sum := mload(z)
                    sum := add(sum, mul(a0, sar(192, mload(shr(240, mload(add(p, 0)))))))
                    sum := add(sum, mul(a1, sar(192, mload(shr(240, mload(add(p, 2)))))))
                    sum := add(sum, mul(a2, sar(192, mload(shr(240, mload(add(p, 4)))))))
                    sum := add(sum, mul(a3, sar(192, mload(shr(240, mload(add(p, 6)))))))
                    sum := add(sum, mul(a4, sar(192, mload(shr(240, mload(add(p, 8)))))))
                    sum := add(sum, mul(a5, sar(192, mload(shr(240, mload(add(p, 10)))))))
                    sum := add(sum, mul(a6, sar(192, mload(shr(240, mload(add(p, 12)))))))
                    sum := add(sum, mul(a7, sar(192, mload(shr(240, mload(add(p, 14)))))))
                    mstore(z, sum)
                    p := add(p, 16)
                }
            }
        }
    }

    function project(uint256 index, uint256 width, uint256 total, bytes calldata proof, bytes calldata pair)
        external
        view
        returns (bytes memory answer, uint256 used)
    {
        uint256 start = gasleft();
        require(width == 1536 || width == 2048 || width == 5120);
        uint256 step = 122880 / width;
        require(total > 0 && total <= step * 8 && pair.length == width * 16);
        uint256 count = (total + step - 1) / step;
        require(index + count <= 8028 && proof.length >= 416 * count + 32);
        bytes memory table;
        assembly ("memory-safe") {
            if gt(mload(64), 992) { revert(0, 0) }
            table := 992
            mstore(64, 55328)
        }
        assembly ("memory-safe") { mstore(table, 54256) }
        copy(a, 1024, 24575);
        copy(b, 25599, 24575);
        copy(c, 50174, 5106);
        require(sha256(table) == dictionary, "dictionary");
        bytes memory page = new bytes(245792);
        bytes memory input = new bytes(width * 32);
        answer = new bytes(total * 32);
        assembly ("memory-safe") {
            for { let i := 0 } lt(i, width) { i := add(i, 1) } {
                let lanes := calldataload(add(pair.offset, mul(16, i)))
                let v := sar(192, lanes)
                let t := signextend(7, shr(128, lanes))
                let bound := shl(61, 1)
                if or(iszero(lt(add(v, bound), shl(1, bound))), iszero(lt(add(t, bound), shl(1, bound)))) { revert(
                    0,
                    0
                ) }
                mstore(add(add(input, 32), shl(5, i)), add(v, shl(128, t)))
            }
        }
        uint256 cursor = 416 * count;
        uint256 mask = uint256(bytes32(proof[cursor:cursor + 32]));
        require(mask >> count == 0);
        cursor += 32;
        for (uint256 j; j < count; j++) {
            uint256 rows = total - j * step;
            if (rows > step) rows = step;
            cursor = fetch(proof, cursor, ((mask >> j) & 1) != 0, page, 2 * width * rows);
            verify(index + j, width, rows, page, proof[j * 416:j * 416 + 416]);
            dot(page, input, answer, j * step, width, rows);
        }
        require(cursor == proof.length);
        used = start - gasleft();
    }
}
