using System;
using System.Collections.Generic;
using System.Text;
using HukukRag.Core.Entities;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.DataAccess.Repositories
{
    public class Repository<TEntity> : IGenericRepository<TEntity> where TEntity : BaseEntity
    {
        protected readonly DatabaseConnection _dbContext;
        private readonly DbSet<TEntity> _dbSet;
        public Repository(DatabaseConnection dbContext)
        {
            _dbContext = dbContext;
            _dbSet = _dbContext.Set<TEntity>();
        }


        public void Create(TEntity entity)
        {
           _dbSet.Add(entity);
        }

        public void Delete(TEntity entity)
        {
            _dbSet.Remove(entity);
        }

        public void DeleteRange(IEnumerable<TEntity> entities)
        {
            _dbSet.RemoveRange(entities);
        }

        public IQueryable<TEntity> GetAll()
        {
            // IQueryable: sorgu henüz çalışmaz; Service'te .Where(...), .ToList() eklendiğinde SQL'e gider
            return _dbSet;
        }

        public async Task<TEntity?> GetById(Guid id)
        {
            // FindAsync birincil anahtara (Id) göre arar; bulamazsa null döner
            return await _dbSet.FindAsync(id);
        }

        public void Update(TEntity entity)
        {
            entity.UpdatedAt = DateTime.UtcNow; // BaseEntity kısıtı sayesinde erişilebiliyor
            _dbSet.Update(entity);
        }
    }
}
