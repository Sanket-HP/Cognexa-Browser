const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("LandRegistry", function () {
  let landRegistry;
  let owner;
  let addr1;
  let addr2;

  beforeEach(async function () {
    [owner, addr1, addr2] = await ethers.getSigners();
    const LandRegistry = await ethers.getContractFactory("LandRegistry");
    landRegistry = await LandRegistry.deploy();
    await landRegistry.waitForDeployment();
  });

  describe("Deployment", function () {
    it("should set the deployer as admin", async function () {
      expect(await landRegistry.admin()).to.equal(owner.address);
    });

    it("should start with zero land count", async function () {
      expect(await landRegistry.landCount()).to.equal(0);
    });
  });

  describe("Register Land", function () {
    it("should register a new land parcel", async function () {
      const tx = await landRegistry.registerLand(
        "123 Main Street, Mumbai",
        500,
        "QmTestHash123"
      );
      const receipt = await tx.wait();

      expect(await landRegistry.landCount()).to.equal(1);

      const land = await landRegistry.getLandDetails(1);
      expect(land.id).to.equal(1);
      expect(land.owner).to.equal(owner.address);
      expect(land.location).to.equal("123 Main Street, Mumbai");
      expect(land.area).to.equal(500);
      expect(land.ipfsHash).to.equal("QmTestHash123");
      expect(land.isRegistered).to.be.true;
    });

    it("should emit LandRegistered event", async function () {
      await expect(
        landRegistry.registerLand("Test Location", 100, "QmHash1")
      ).to.emit(landRegistry, "LandRegistered");
    });

    it("should reject empty location", async function () {
      await expect(
        landRegistry.registerLand("", 100, "QmHash1")
      ).to.be.revertedWith("Location cannot be empty");
    });

    it("should reject zero area", async function () {
      await expect(
        landRegistry.registerLand("Location", 0, "QmHash1")
      ).to.be.revertedWith("Area must be greater than zero");
    });

    it("should reject empty IPFS hash", async function () {
      await expect(
        landRegistry.registerLand("Location", 100, "")
      ).to.be.revertedWith("IPFS hash cannot be empty");
    });
  });

  describe("Transfer Ownership", function () {
    beforeEach(async function () {
      await landRegistry.registerLand("Test Location", 200, "QmHash1");
    });

    it("should transfer ownership to another address", async function () {
      await landRegistry.transferOwnership(1, addr1.address);

      const land = await landRegistry.getLandDetails(1);
      expect(land.owner).to.equal(addr1.address);
    });

    it("should emit OwnershipTransferred event", async function () {
      await expect(landRegistry.transferOwnership(1, addr1.address))
        .to.emit(landRegistry, "OwnershipTransferred");
    });

    it("should reject transfer by non-owner", async function () {
      await expect(
        landRegistry.connect(addr1).transferOwnership(1, addr2.address)
      ).to.be.revertedWith("Only the owner can perform this action");
    });

    it("should reject transfer to zero address", async function () {
      await expect(
        landRegistry.transferOwnership(1, ethers.ZeroAddress)
      ).to.be.revertedWith("New owner cannot be zero address");
    });

    it("should reject transfer to self", async function () {
      await expect(
        landRegistry.transferOwnership(1, owner.address)
      ).to.be.revertedWith("Cannot transfer to yourself");
    });

    it("should update owner land lists after transfer", async function () {
      await landRegistry.transferOwnership(1, addr1.address);

      const ownerLands = await landRegistry.getLandsByOwner(owner.address);
      expect(ownerLands.length).to.equal(0);

      const addr1Lands = await landRegistry.getLandsByOwner(addr1.address);
      expect(addr1Lands.length).to.equal(1);
      expect(addr1Lands[0]).to.equal(1);
    });
  });

  describe("Verify Land", function () {
    it("should return registered status for existing land", async function () {
      await landRegistry.registerLand("Verified Location", 300, "QmHash2");

      const result = await landRegistry.verifyLand(1);
      expect(result.isRegistered).to.be.true;
      expect(result.owner).to.equal(owner.address);
      expect(result.location).to.equal("Verified Location");
    });

    it("should return false for non-existent land", async function () {
      const result = await landRegistry.verifyLand(999);
      expect(result.isRegistered).to.be.false;
    });
  });

  describe("Update Document", function () {
    beforeEach(async function () {
      await landRegistry.registerLand("Doc Location", 150, "QmOldHash");
    });

    it("should update the IPFS hash", async function () {
      await landRegistry.updateDocument(1, "QmNewHash");

      const land = await landRegistry.getLandDetails(1);
      expect(land.ipfsHash).to.equal("QmNewHash");
    });

    it("should emit LandDocumentUpdated event", async function () {
      await expect(landRegistry.updateDocument(1, "QmNewHash")).to.emit(
        landRegistry,
        "LandDocumentUpdated"
      );
    });

    it("should reject update by non-owner", async function () {
      await expect(
        landRegistry.connect(addr1).updateDocument(1, "QmNewHash")
      ).to.be.revertedWith("Only the owner can perform this action");
    });
  });
});

async function getBlockTimestamp() {
  const block = await ethers.provider.getBlock("latest");
  return block.timestamp;
}
