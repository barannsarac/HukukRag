using System;
using System.Collections.Generic;
using System.Text;
using HukukRag.Core.Entities;

namespace HukukRag.DataAccess.Repositories
{
    public interface IGenericRepository<TEntity> where TEntity : BaseEntity
    {
        // CRUD
        void Create(TEntity entity);
        IQueryable<TEntity> GetAll();
        Task<TEntity?> GetById(Guid id);
        void Update(TEntity entity);
        void Delete(TEntity entity);
        void DeleteRange(IEnumerable<TEntity> entities);
    }
}
