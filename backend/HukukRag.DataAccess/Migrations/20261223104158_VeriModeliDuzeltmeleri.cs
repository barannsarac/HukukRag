using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace HukukRag.DataAccess.Migrations
{
    /// <inheritdoc />
    public partial class VeriModeliDuzeltmeleri : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_MessageSources_Documents_DocumentId",
                table: "MessageSources");

            migrationBuilder.DropIndex(
                name: "IX_ChatSessionDocuments_ChatSessionId",
                table: "ChatSessionDocuments");

            migrationBuilder.AlterColumn<string>(
                name: "Email",
                table: "Users",
                type: "nvarchar(256)",
                maxLength: 256,
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(max)");

            migrationBuilder.AddColumn<int>(
                name: "ChunkType",
                table: "MessageSources",
                type: "int",
                nullable: false,
                defaultValue: 0);

            migrationBuilder.AddColumn<int>(
                name: "Sayfa",
                table: "MessageSources",
                type: "int",
                nullable: true);

            migrationBuilder.AddColumn<bool>(
                name: "IsActive",
                table: "Documents",
                type: "bit",
                nullable: false,
                defaultValue: true);

            migrationBuilder.CreateIndex(
                name: "IX_Users_Email",
                table: "Users",
                column: "Email",
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_ChatSessionDocuments_ChatSessionId_DocumentId",
                table: "ChatSessionDocuments",
                columns: new[] { "ChatSessionId", "DocumentId" },
                unique: true);

            migrationBuilder.AddForeignKey(
                name: "FK_MessageSources_Documents_DocumentId",
                table: "MessageSources",
                column: "DocumentId",
                principalTable: "Documents",
                principalColumn: "Id",
                onDelete: ReferentialAction.Restrict);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_MessageSources_Documents_DocumentId",
                table: "MessageSources");

            migrationBuilder.DropIndex(
                name: "IX_Users_Email",
                table: "Users");

            migrationBuilder.DropIndex(
                name: "IX_ChatSessionDocuments_ChatSessionId_DocumentId",
                table: "ChatSessionDocuments");

            migrationBuilder.DropColumn(
                name: "ChunkType",
                table: "MessageSources");

            migrationBuilder.DropColumn(
                name: "Sayfa",
                table: "MessageSources");

            migrationBuilder.DropColumn(
                name: "IsActive",
                table: "Documents");

            migrationBuilder.AlterColumn<string>(
                name: "Email",
                table: "Users",
                type: "nvarchar(max)",
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(256)",
                oldMaxLength: 256);

            migrationBuilder.CreateIndex(
                name: "IX_ChatSessionDocuments_ChatSessionId",
                table: "ChatSessionDocuments",
                column: "ChatSessionId");

            migrationBuilder.AddForeignKey(
                name: "FK_MessageSources_Documents_DocumentId",
                table: "MessageSources",
                column: "DocumentId",
                principalTable: "Documents",
                principalColumn: "Id",
                onDelete: ReferentialAction.Cascade);
        }
    }
}
