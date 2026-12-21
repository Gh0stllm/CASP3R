// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

contract Tiles {
    bytes32 constant ROOT = 0x9e1ada4b509cda17ad960b9b68eb7a6e35425561594ca144bba8de19ada8ae2b;

    // Each leaf authenticates 64 complete rows, including width and starting tile.
    function verify(uint256 id, uint256 width, bytes memory leaf, bytes calldata proof) private view {
        uint256 first = 0x1000000 + (id >> 32);
        assembly ("memory-safe") {
            mstore(add(leaf, 32), id)
            mstore(add(leaf, 64), width)
            for { let j := 0 } lt(j, width) { j := add(j, 32) } {
                mstore(add(add(leaf, 96), j), extcodehash(add(first, shr(5, j))))
            }
        }
        bytes32 h = sha256(leaf);
        for (uint256 j; j < 13; j++) {
            bytes32 sibling = bytes32(proof[j * 32:j * 32 + 32]);
            h = (id & 1) == 0 ? sha256(abi.encode(h, sibling)) : sha256(abi.encode(sibling, h));
            id >>= 1;
        }
        require(h == ROOT, "proof");
    }

    function evaluate(
        uint256 first,
        uint256 width,
        bytes memory input,
        bytes memory answer,
        uint256 offset,
        bytes memory tmp
    ) private view {
        assembly ("memory-safe") {
            let end := add(add(input, 32), shl(5, width))
            let out := add(add(answer, 32), shl(5, offset))
            let scratch := add(tmp, 32)
            for { let k := 0 } lt(k, 4) { k := add(k, 1) } {
                for { let p := add(input, 32) } lt(p, end) { p := add(p, 4096) } {
                    if iszero(staticcall(gas(), first, p, 4096, scratch, 512)) { revert(0, 0) }
                    if iszero(eq(returndatasize(), 512)) { revert(0, 0) }
                    first := add(first, 1)
                    for { let j := 0 } lt(j, 512) { j := add(j, 32) } {
                        let q := add(out, j)
                        mstore(q, add(mload(q), mload(add(scratch, j))))
                    }
                }
                out := add(out, 512)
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
        require(total > 0 && total % 64 == 0 && total * width <= 16_000_000 && pair.length == width * 16);
        uint256 count = total / 64;
        require(
            uint32(index) + count <= 8172 && (index >> 32) + count * (width / 32) <= 478272
                && proof.length == 416 * count
        );
        bytes memory input = new bytes(width * 32);
        answer = new bytes(total * 32);
        assembly ("memory-safe") {
            for { let i := 0 } lt(i, width) { i := add(i, 1) } {
                let a := calldataload(add(pair.offset, mul(16, i)))
                let v := sar(192, a)
                let t := signextend(7, shr(128, a))
                let bound := shl(61, 1)
                if or(iszero(lt(add(v, bound), shl(1, bound))), iszero(lt(add(t, bound), shl(1, bound)))) { revert(
                    0,
                    0
                ) }
                mstore(add(add(input, 32), shl(5, i)), add(v, shl(128, t)))
            }
        }
        bytes memory leaf = new bytes(width + 64);
        bytes memory tmp = new bytes(512);
        for (uint256 j; j < count; j++) {
            verify(index, width, leaf, proof[j * 416:j * 416 + 416]);
            evaluate(0x1000000 + (index >> 32), width, input, answer, 64 * j, tmp);
            index += 1 + ((width / 32) << 32);
        }
        used = start - gasleft();
    }
}
