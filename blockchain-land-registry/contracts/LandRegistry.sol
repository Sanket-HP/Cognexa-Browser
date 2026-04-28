// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title Land Registry — on-chain land registration and ownership transfer
/// @notice Stores land records with IPFS document hashes and supports ownership transfer
contract LandRegistry {
    // ----------------------------------------------------------------
    // Types
    // ----------------------------------------------------------------

    struct Land {
        uint256 id;
        address owner;
        string location;
        uint256 area; // in square meters
        string ipfsHash; // IPFS CID of the land document
        bool isRegistered;
        uint256 timestamp;
    }

    // ----------------------------------------------------------------
    // State
    // ----------------------------------------------------------------

    uint256 public landCount;
    mapping(uint256 => Land) public lands;
    mapping(address => uint256[]) private ownerLands;

    address public admin;

    // ----------------------------------------------------------------
    // Events
    // ----------------------------------------------------------------

    event LandRegistered(
        uint256 indexed id,
        address indexed owner,
        string location,
        uint256 area,
        string ipfsHash,
        uint256 timestamp
    );

    event OwnershipTransferred(
        uint256 indexed id,
        address indexed previousOwner,
        address indexed newOwner,
        uint256 timestamp
    );

    event LandDocumentUpdated(
        uint256 indexed id,
        string oldIpfsHash,
        string newIpfsHash,
        uint256 timestamp
    );

    // ----------------------------------------------------------------
    // Modifiers
    // ----------------------------------------------------------------

    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin can perform this action");
        _;
    }

    modifier onlyOwner(uint256 _landId) {
        require(lands[_landId].isRegistered, "Land does not exist");
        require(lands[_landId].owner == msg.sender, "Only the owner can perform this action");
        _;
    }

    modifier landExists(uint256 _landId) {
        require(lands[_landId].isRegistered, "Land does not exist");
        _;
    }

    // ----------------------------------------------------------------
    // Constructor
    // ----------------------------------------------------------------

    constructor() {
        admin = msg.sender;
    }

    // ----------------------------------------------------------------
    // Core functions
    // ----------------------------------------------------------------

    /// @notice Register a new land parcel
    /// @param _location  Human-readable location description
    /// @param _area      Area in square meters
    /// @param _ipfsHash  IPFS CID of the supporting document
    /// @return id        The ID of the newly registered land
    function registerLand(
        string memory _location,
        uint256 _area,
        string memory _ipfsHash
    ) external returns (uint256) {
        require(bytes(_location).length > 0, "Location cannot be empty");
        require(_area > 0, "Area must be greater than zero");
        require(bytes(_ipfsHash).length > 0, "IPFS hash cannot be empty");

        landCount++;
        uint256 newId = landCount;

        lands[newId] = Land({
            id: newId,
            owner: msg.sender,
            location: _location,
            area: _area,
            ipfsHash: _ipfsHash,
            isRegistered: true,
            timestamp: block.timestamp
        });

        ownerLands[msg.sender].push(newId);

        emit LandRegistered(newId, msg.sender, _location, _area, _ipfsHash, block.timestamp);

        return newId;
    }

    /// @notice Transfer ownership of a land parcel to another address
    /// @param _landId   The ID of the land to transfer
    /// @param _newOwner The address of the new owner
    function transferOwnership(
        uint256 _landId,
        address _newOwner
    ) external onlyOwner(_landId) {
        require(_newOwner != address(0), "New owner cannot be zero address");
        require(_newOwner != msg.sender, "Cannot transfer to yourself");

        address previousOwner = lands[_landId].owner;
        lands[_landId].owner = _newOwner;
        lands[_landId].timestamp = block.timestamp;

        // Remove from previous owner's list
        _removeLandFromOwner(previousOwner, _landId);

        // Add to new owner's list
        ownerLands[_newOwner].push(_landId);

        emit OwnershipTransferred(_landId, previousOwner, _newOwner, block.timestamp);
    }

    /// @notice Update the IPFS document hash for a land parcel
    /// @param _landId      The ID of the land
    /// @param _newIpfsHash The new IPFS CID
    function updateDocument(
        uint256 _landId,
        string memory _newIpfsHash
    ) external onlyOwner(_landId) {
        require(bytes(_newIpfsHash).length > 0, "IPFS hash cannot be empty");

        string memory oldHash = lands[_landId].ipfsHash;
        lands[_landId].ipfsHash = _newIpfsHash;
        lands[_landId].timestamp = block.timestamp;

        emit LandDocumentUpdated(_landId, oldHash, _newIpfsHash, block.timestamp);
    }

    // ----------------------------------------------------------------
    // View functions
    // ----------------------------------------------------------------

    /// @notice Get full details of a land parcel
    function getLandDetails(uint256 _landId)
        external
        view
        landExists(_landId)
        returns (
            uint256 id,
            address owner,
            string memory location,
            uint256 area,
            string memory ipfsHash,
            bool isRegistered,
            uint256 timestamp
        )
    {
        Land storage land = lands[_landId];
        return (
            land.id,
            land.owner,
            land.location,
            land.area,
            land.ipfsHash,
            land.isRegistered,
            land.timestamp
        );
    }

    /// @notice Verify whether a land parcel is registered and return its owner
    function verifyLand(uint256 _landId)
        external
        view
        returns (bool isRegistered, address owner, string memory location)
    {
        Land storage land = lands[_landId];
        return (land.isRegistered, land.owner, land.location);
    }

    /// @notice Get all land IDs owned by an address
    function getLandsByOwner(address _owner)
        external
        view
        returns (uint256[] memory)
    {
        return ownerLands[_owner];
    }

    // ----------------------------------------------------------------
    // Internal helpers
    // ----------------------------------------------------------------

    function _removeLandFromOwner(address _owner, uint256 _landId) internal {
        uint256[] storage landIds = ownerLands[_owner];
        for (uint256 i = 0; i < landIds.length; i++) {
            if (landIds[i] == _landId) {
                landIds[i] = landIds[landIds.length - 1];
                landIds.pop();
                break;
            }
        }
    }
}
