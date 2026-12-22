// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Measure {
    function run(address target, bytes calldata data) external view returns (uint used,bytes32 digest) {
        uint start=gasleft();
        (bool ok, bytes memory result)=target.staticcall(data);
        require(ok);
        used=start-gasleft();
        digest=sha256(result);
    }
}
