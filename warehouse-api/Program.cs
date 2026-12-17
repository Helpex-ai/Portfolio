using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddDbContext<Db>(o => o.UseSqlite("Data Source=warehouse.db"));
var app = builder.Build();

using (var scope = app.Services.CreateScope())
    scope.ServiceProvider.GetRequiredService<Db>().Database.EnsureCreated();

app.MapGet("/products", async (Db db) => await db.Products.ToListAsync());

app.MapPost("/products", async (NewProduct p, Db db) =>
{
    if (string.IsNullOrWhiteSpace(p.Name) || p.Quantity < 0)
        return Results.BadRequest("Invalid product");
    var product = new Product { Name = p.Name, Quantity = p.Quantity };
    db.Products.Add(product);
    await db.SaveChangesAsync();
    return Results.Created($"/products/{product.Id}", product);
});

// Атомарное изменение остатка: не даёт уйти в минус при параллельных запросах.
app.MapPost("/products/{id:int}/stock", async (int id, int delta, Db db) =>
{
    var rows = await db.Products
        .Where(p => p.Id == id && p.Quantity + delta >= 0)
        .ExecuteUpdateAsync(s => s.SetProperty(p => p.Quantity, p => p.Quantity + delta));
    return rows == 1 ? Results.NoContent() : Results.Conflict("Not found or not enough stock");
});

app.Run();

record NewProduct(string Name, int Quantity);

class Product
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public int Quantity { get; set; }
}

class Db(DbContextOptions<Db> options) : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();
}
