// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

contract Tiles {
    bytes32 constant ROOT = 0xade51f3cba426818995902a30b70147cbede7cf4c24c9ce4e418c11efbe1646e;

    // Each leaf authenticates 64 complete rows, including width and starting tile.
    function verify(uint256 id, uint256 width, bytes memory leaf, bytes calldata proof) private view {
        uint256 first = 0x1000000 + (id >> 32);
        assembly ("memory-safe") {
            mstore(add(leaf, 32), id)
            mstore(add(leaf, 64), width)
            for { let j := 0 } lt(j, sub(mload(leaf), 64)) { j := add(j, 32) } {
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
                for { let p := add(input, 32) } lt(p, end) { p := add(p, 6144) } {
                    let size := sub(end, p)
                    if gt(size, 6144) { size := 6144 }
                    if iszero(staticcall(gas(), first, p, size, scratch, 512)) { revert(0, 0) }
                    if iszero(eq(returndatasize(), 512)) { revert(0, 0) }
                    first := add(first, 1)
                    mstore(add(out, 0), add(mload(add(out, 0)), mload(add(scratch, 0))))
                    mstore(add(out, 32), add(mload(add(out, 32)), mload(add(scratch, 32))))
                    mstore(add(out, 64), add(mload(add(out, 64)), mload(add(scratch, 64))))
                    mstore(add(out, 96), add(mload(add(out, 96)), mload(add(scratch, 96))))
                    mstore(add(out, 128), add(mload(add(out, 128)), mload(add(scratch, 128))))
                    mstore(add(out, 160), add(mload(add(out, 160)), mload(add(scratch, 160))))
                    mstore(add(out, 192), add(mload(add(out, 192)), mload(add(scratch, 192))))
                    mstore(add(out, 224), add(mload(add(out, 224)), mload(add(scratch, 224))))
                    mstore(add(out, 256), add(mload(add(out, 256)), mload(add(scratch, 256))))
                    mstore(add(out, 288), add(mload(add(out, 288)), mload(add(scratch, 288))))
                    mstore(add(out, 320), add(mload(add(out, 320)), mload(add(scratch, 320))))
                    mstore(add(out, 352), add(mload(add(out, 352)), mload(add(scratch, 352))))
                    mstore(add(out, 384), add(mload(add(out, 384)), mload(add(scratch, 384))))
                    mstore(add(out, 416), add(mload(add(out, 416)), mload(add(scratch, 416))))
                    mstore(add(out, 448), add(mload(add(out, 448)), mload(add(scratch, 448))))
                    mstore(add(out, 480), add(mload(add(out, 480)), mload(add(scratch, 480))))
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
        uint256 step = 4 * ((width + 191) / 192);
        require(uint32(index) + count <= 8172 && (index >> 32) + count * step <= 320640 && proof.length == 416 * count);
        bytes memory input = new bytes(width * 32);
        answer = new bytes(total * 32);
        assembly ("memory-safe") {
            for { let i := 0 } lt(i, width) { i := add(i, 1) } {
                let a := calldataload(add(pair.offset, mul(16, i)))
                let v := sar(192, a)
                let t := signextend(7, shr(128, a))
                let bound := shl(61, 1)
                if or(iszero(lt(add(v, bound), shl(1, bound))), iszero(lt(add(t, bound), shl(1, bound)))) {
                    revert(0, 0)
                }
                mstore(add(add(input, 32), shl(5, i)), add(v, shl(128, t)))
            }
        }
        bytes memory leaf = new bytes(step * 32 + 64);
        bytes memory tmp = new bytes(512);
        for (uint256 j; j < count; j++) {
            verify(index, width, leaf, proof[j * 416:j * 416 + 416]);
            evaluate(0x1000000 + (index >> 32), width, input, answer, 64 * j, tmp);
            index += 1 + (step << 32);
        }
        used = start - gasleft();
    }
}
