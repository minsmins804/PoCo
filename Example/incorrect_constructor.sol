// SPDX-License-Identifier: MIT
pragma solidity 0.8.23;

contract Missing {
    address public owner;

    modifier onlyowner {
        require(msg.sender == owner, "Not owner");
        _;
    }

    function IamMissing() public {
        owner = msg.sender;
    }

    function withdraw() public onlyowner {
        payable(owner).transfer(address(this).balance);
    }

    receive() external payable {}
}