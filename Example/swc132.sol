// SPDX-License-Identifier: MIT
pragma solidity 0.8.23;

contract MyAdvancedToken {
    string public name = "Advanced Token";
    string public symbol = "ADT";
    uint256 public totalSupply;

    mapping (address => uint256) public balanceOf;
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner {
        require(msg.sender == owner, "Not owner");
        _;
    }

    // =========================================================================
    // LỖ HỔNG 1: SỬ DỤNG STRICT BALANCE TRONG ASSERT (DỄ BỊ DOS KHÓA CHẾT CONTRACT)
    // =========================================================================
    // Lỗi này cho phép Hacker ép gửi tiền mặt vào contract (qua selfdestruct hoặc vm.deal)
    // làm phá vỡ sự cân bằng của lệnh assert, khiến hàm bị kẹt cứng (DoS) vĩnh viễn.
    function migrate_and_destroy() public onlyOwner {
        assert(address(this).balance == totalSupply);                                             
        payable(owner).transfer(address(this).balance);
    }

    // Hàm buy token để tạo trạng thái ban đầu
    function buy() payable public {
        uint256 amount = msg.value;                                          
        balanceOf[msg.sender] += amount;                  
        totalSupply += amount;                            
    }

    receive() external payable {}
}