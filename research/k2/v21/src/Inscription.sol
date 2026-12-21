// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Receipt index only. The archive bytes reside in transaction inputs.
contract Inscription {
    bytes32 public immutable root;
    bytes32 public constant archive = 0xb432fc45d0a2f3ef5142e59564a3486c2f0ce141ba7f4489cc238e58851cfe7a;
    bytes32 public constant checkpoint = 0x6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365;
    uint256 public published;
    mapping(uint256 => uint256) public seen;
    event Chunk(uint256 indexed index, bytes32 indexed digest);

    constructor(bytes32 archiveRoot) {
        root = archiveRoot;
    }

    function publish(uint256 index, bytes32[14] calldata path, bytes calldata payload) external {
        require(index < 11825 && payload.length == (index == 11824 ? 16399 : 120000));
        uint256 bucket = index >> 8;
        uint256 mask = 1 << (index & 255);
        require(seen[bucket] & mask == 0, "duplicate");
        bytes32 d = sha256(payload);
        bytes32 h = sha256(abi.encode(index, d));
        for (uint256 j; j < 14; j++) {
            h = ((index >> j) & 1) == 0 ? sha256(abi.encode(h, path[j])) : sha256(abi.encode(path[j], h));
        }
        require(h == root, "proof");
        seen[bucket] |= mask;
        ++published;
        emit Chunk(index, d);
    }
}
