// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import "./Student.sol";

/// Same model pages as Student. Compute eight products per 256-bit MUL.
/// export28.py establishes the no-carry condition for the trusted model.
contract Packed is Student {
    constructor(address[] memory data, bytes32 expected) Student(data,expected) {}

    // Groups of 32 are transposed into four words of eight reversed uint32 lanes.
    // offset = 128 for signed inputs, 0 for ReLU. Correction uses original x.
    function pack(int[] memory x, uint offset)
        private pure returns (uint[] memory lanes, int correction)
    {
        lanes = new uint[](x.length / 8);
        unchecked {
            for (uint j; j < x.length; j += 32) {
                for (uint r; r < 4; ++r) {
                    uint word;
                    for (uint k; k < 8; ++k) {
                        int value = x[j + k * 4 + 3 - r];
                        correction += value;
                        word |= uint(value + int(offset)) << (32 * k);
                    }
                    lanes[j / 8 + r] = word;
                }
            }
            correction *= 128;
        }
    }

    function packedDot(uint row, uint[] memory lanes, uint offset) private pure returns (int acc) {
        assembly ("memory-safe") {
            let mask := 0x000000ff000000ff000000ff000000ff000000ff000000ff000000ff000000ff
            let flip := 0x8080808080808080808080808080808080808080808080808080808080808080
            let ones := 0x0000000100000001000000010000000100000001000000010000000100000001
            let end := add(row, shl(3, mload(lanes)))
            let t := add(lanes, 32)
            for {} lt(row, end) { row := add(row, 32) t := add(t, 128) } {
                let w := xor(mload(row), flip)
                let a := and(w, mask)
                let b := and(shr(8,w), mask)
                let c := and(shr(16,w), mask)
                let d := and(shr(24,w), mask)
                acc := add(acc, shr(224, mul(a, mload(t))))
                acc := add(acc, shr(224, mul(b, mload(add(t,32)))))
                acc := add(acc, shr(224, mul(c, mload(add(t,64)))))
                acc := add(acc, shr(224, mul(d, mload(add(t,96)))))
                if offset {
                    let total := shr(224, mul(ones, add(add(a,b),add(c,d))))
                    acc := sub(acc, mul(offset, total))
                }
            }
        }
    }

    function language(uint p, uint[] memory seq, uint n) internal pure override returns (uint token) {
        int[] memory x = new int[](192);
        int[] memory h = new int[](96);
        unchecked {
            for (uint j; j < n && j < 12; ++j) {
                uint row = p + EMB + 16 * indexOf(p, seq[n - 1 - j]);
                for (uint k; k < 16; ++k) x[(11 - j) * 16 + k] = s8(row + k);
            }
            (uint[] memory lanes, int correction) = pack(x, 128);
            for (uint j; j < 96; ++j) {
                uint row = p + HIDDEN + j * 196;
                int y = packedDot(row + 4, lanes, 128) + bias(row) - correction;
                if (y > 0) h[j] = y;
            }
            (lanes, correction) = pack(h, 0);
            int best = type(int).min;
            for (uint j; j < CLASSES; ++j) {
                uint row = p + HEAD + j * 102;
                int y = packedDot(row + 6, lanes, 0) + bias(row + 2) - correction;
                if (y > best) {
                    best = y;
                    token = u16(row);
                }
            }
        }
    }
}
