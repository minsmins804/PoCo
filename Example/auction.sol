// SPDX-License-Identifier: MIT
pragma solidity 0.8.23;

// =========================================================================
// KỊCH BẢN 1: HỢP ĐỒNG DÍNH LỖ HỔNG DOS (SWC-113)
// =========================================================================
contract DosAuction {
    address public currentFrontrunner;
    uint256 public currentBid;

    // Hàm nhận lượt đấu giá, tự động hoàn trả tiền cho người giữ giá cũ
    function bid() payable public {
        require(msg.value > currentBid, "Bid must be higher than current bid");

        if (currentFrontrunner != address(0)) {
            // 🔴 LỖ HỔNG CHÍ MẠNG: Ép buộc lệnh hoàn tiền (Push) phải thành công thông qua require()
            // Nếu một Contract độc hại (ví dụ: fallback chỉ chứa revert()) lên làm Frontrunner,
            // lệnh send này sẽ LUÔN LUÔN TRẢ VỀ FALSE -> làm hàm bid() bị kẹt cứng (DoS) vĩnh viễn, không ai bid tiếp được.
            require(payable(currentFrontrunner).send(currentBid), "Refund failed, transaction reverted.");
        }

        currentFrontrunner = msg.sender;
        currentBid         = msg.value;
    }
}


// =========================================================================
// KỊCH BẢN 2: HỢP ĐỒNG ĐÃ ĐƯỢC VÁ LỖ HỔNG (MẪU ĐỐI CHỨNG AN TOÀN)
// =========================================================================
// contract SecureAuction {
//     address public currentFrontrunner;
//     uint256 public currentBid;
    
//     // Sử dụng mapping để lưu quỹ hoàn trả thay vì chuyển trực tiếp
//     mapping(address => uint256) public refunds;

//     // Người dùng tham gia đấu giá, hệ thống chỉ ghi nhận công nợ (Pull pattern)
//     function bid() payable external {
//         require(msg.value > currentBid, "Bid must be higher than current bid");

//         if (currentFrontrunner != address(0)) {
//             // ✅ GIẢI PHÁP: Lưu số tiền hoàn trả vào sổ cái nội bộ, hoàn toàn tách biệt lệnh gọi bên ngoài
//             refunds[currentFrontrunner] += currentBid;
//         }

//         currentFrontrunner = msg.sender;
//         currentBid         = msg.value;
//     }

//     // Cho phép người dùng bị vượt mặt chủ động vào rút tiền của họ về
//     function withdraw() external {
//         uint256 refund = refunds[msg.sender];
        
//         // Thực hiện kỹ thuật Checks-Effects-Interactions để né luôn lỗi Reentrancy
//         refunds[msg.sender] = 0;

//         // Lệnh gửi tiền thực hiện độc lập, nếu có thất bại thì chỉ ảnh hưởng duy nhất người rút tiền này
//         bool success = payable(msg.sender).send(refund);
//         require(success, "Withdraw failed");
//     }
// }