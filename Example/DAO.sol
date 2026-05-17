// SPDX-License-Identifier: MIT
pragma solidity 0.8.23;

contract SimpleDAO {
    mapping (address => uint256) public credit;

    function donate(address to) payable public {
        credit[to] += msg.value;
    }

    // =========================================================================
    // LỖ HỔNG CHÍ MẠNG: REENTRANCY (SWC-107)
    // =========================================================================
    function withdraw(uint256 amount) public {
        if (credit[msg.sender] >= amount) {
            // Lệnh chuyển tiền thực thi TRƯỚC KHI sổ cái kịp khấu trừ số dư.
            (bool success, ) = msg.sender.call{value: amount}("");
            require(success, "Transfer failed");

            // Dòng cập nhật trạng thái nằm ở cuối -> Kẻ tấn công sẽ re-enter liên tục vào lệnh call phía trên
            credit[msg.sender] -= amount;
        }
    }

    function queryCredit(address to) view public returns(uint256) {
        return credit[to];
    }

    // Bổ sung hàm nhận tiền để môi trường Sandbox Foundry (vm.deal) nạp tiền mồi dễ dàng
    receive() external payable {}
}